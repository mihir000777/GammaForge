SELECT department , COUNT ( * ) AS total_emp , AVG ( salary ) AS avg_sal FROM employees GROUP BY department ORDER BY total_emp DESC ;
