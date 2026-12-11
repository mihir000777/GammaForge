/* Seekable, perspective-projected geometry from the website's published COBOL run. */
(() => {
  const graph = window.EVIDENCE.graph;
  const groups = new Map();
  for (const node of graph.nodes) {
    if (!groups.has(node.depth)) groups.set(node.depth, []);
    groups.get(node.depth).push(node);
  }
  const points = graph.nodes.map(node => {
    const ring = groups.get(node.depth);
    const j = ring.indexOf(node), r = node.depth === 0 ? 0 : 112 + 47 * node.depth;
    const y = 1 - 2 * (j+.5) / ring.length, az = 2.39996 * j + node.depth * 1.16;
    return [r*Math.sqrt(1-y*y)*Math.cos(az), r*y, r*Math.sqrt(1-y*y)*Math.sin(az)];
  });
  const graphCtx = document.getElementById('grammar').getContext('2d');
  const cityCtx = document.getElementById('city').getContext('2d');
  function line(ctx,a,b,color,width=1) {
    ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
  }
  function disc(ctx,x,y,r,fill) {
    ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fillStyle=fill;ctx.fill();
  }
  function ground(ctx,x,y,r) {
    ctx.clearRect(0,0,1920,1080);
    const light=ctx.createRadialGradient(x,y,0,x,y,r);
    light.addColorStop(0,'#351c22');light.addColorStop(.58,'#19151b');light.addColorStop(1,'#0c0d10');
    ctx.fillStyle=light;ctx.fillRect(0,0,1920,1080);
    for(let i=-5;i<=5;i++) {
      line(ctx,[x-555,y+i*45],[x+555,y+i*45],'rgba(242,191,190,.045)');
      line(ctx,[x+i*70,y-404],[x+i*70,y+404],'rgba(242,191,190,.045)');
    }
  }
  window.drawGrammar = time => {
    const ctx=graphCtx, cx=1372,cy=530;
    ground(ctx,cx,cy,690);
    const angle=.85+.15*time, zoom=.91+.15*(1-Math.exp(-time*.64));
    const projected=points.map(([x,y,z],i)=>{
      const ax=x*Math.cos(angle)-z*Math.sin(angle),az=x*Math.sin(angle)+z*Math.cos(angle);
      const ay=y*.93-az*.367,bz=y*.367+az*.93, scale=1120/(1120-bz);
      return [cx+ax*scale*1.22*zoom,cy+ay*scale*zoom,bz,scale,i];
    });
    for(const [i,j] of graph.edges) {
      const a=projected[i],b=projected[j];
      line(ctx,a,b,'rgba(249,146,144,.52)',1.8);
      const k=(time*.28+i*.12+j*.06)%1;
      disc(ctx,a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k,2.7,'#ffd5c9');
    }
    for(const p of [...projected].sort((a,b)=>a[2]-b[2])) {
      const [x,y,,s,i]=p, r=(9+Math.sqrt(graph.nodes[i].hits)*1.35)*s;
      const glow=ctx.createRadialGradient(x,y,1,x,y,r*2.5);
      glow.addColorStop(0,'rgba(244,79,75,.42)');glow.addColorStop(1,'rgba(244,79,75,0)');disc(ctx,x,y,r*2.5,glow);
      const material=ctx.createRadialGradient(x-r*.42,y-r*.56,r*.04,x+r*.12,y+r*.18,r*1.1);
      material.addColorStop(0,'#fff5e4');material.addColorStop(.22,'#ffb6a5');material.addColorStop(.52,'#f16965');material.addColorStop(.82,'#842e39');material.addColorStop(1,'#3e1f2a');
      disc(ctx,x,y,r,material);
    }
    const top=[...projected].sort((a,b)=>a[1]-b[1])[0];
    const label=graph.nodes[top[4]].id;
    line(ctx,top,[top[0]+34,top[1]-35],'#e4bcb8');
    ctx.font='22px Consolas';ctx.fillStyle='#f1d6d2';ctx.fillText(label,top[0]+40,top[1]-32);
  };
  const constructs=Object.entries(window.EVIDENCE.constructs);
  function poly(ctx,p,color,edge) {
    ctx.beginPath();ctx.moveTo(...p[0]);p.slice(1).forEach(q=>ctx.lineTo(...q));ctx.closePath();ctx.fillStyle=color;ctx.fill();
    if(edge){ctx.strokeStyle=edge;ctx.lineWidth=.85;ctx.stroke();}
  }
  window.drawCity = time=>{
    const ctx=cityCtx, cx=1375,cy=724;
    ground(ctx,cx,530,690);
    const az=.60+.024*time, co=Math.cos(az),si=Math.sin(az);
    const proj=(x,y,z)=>[cx+x*co-z*si,cy+(x*si+z*co)*.49-y];
    for(let i=-7;i<=7;i++){
      line(ctx,proj(-390,0,i*47),proj(390,0,i*47),'#4b383c');
      line(ctx,proj(i*47,0,-365),proj(i*47,0,365),'#4b383c');
    }
    const bars=constructs.map(([name,count],i)=>({x:(i%9-4)*57,z:(Math.floor(i/9)-3.5)*57,count,name,i}));
    bars.sort((a,b)=>(a.x-b.x)*si+(a.z-b.z)*co);
    for(const {x,z,count,i} of bars){
      const growth=1-Math.pow(1-Math.min(1,Math.max(0,(time-.02*(i%11))/.98)),3);
      const h=Math.max(1.5,count*3.15*growth),w=21;
      const a=proj(x-w,h,z-w),b=proj(x+w,h,z-w),c=proj(x+w,h,z+w),d=proj(x-w,h,z+w);
      poly(ctx,[b,proj(x+w,0,z-w),proj(x+w,0,z+w),c],count?'#84313e':'#47454a','#a64b4f');
      poly(ctx,[d,c,proj(x+w,0,z+w),proj(x-w,0,z+w)],count?'#bd4c51':'#53515a','#aa5152');
      poly(ctx,[a,b,c,d],count>9?'#ff9186':count?'#ca726a':'#84828a','#f5aaa2');
    }
  };
  window.drawGrammar(0);window.drawCity(0);
})();

