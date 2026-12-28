window.GF_DATA = {
 "languages": [
  {
   "graph": {
    "nodes": [
     {
      "id": "start",
      "hits": 63,
      "depth": 0,
      "alts": 1
     },
     {
      "id": "cobol_program",
      "hits": 63,
      "depth": 1,
      "alts": 2
     },
     {
      "id": "data_div",
      "hits": 60,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "identification_div",
      "hits": 63,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "procedure_div",
      "hits": 63,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "data_item",
      "hits": 73,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "statement",
      "hits": 126,
      "depth": 3,
      "alts": 7
     },
     {
      "id": "add_stmt",
      "hits": 6,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "compute_stmt",
      "hits": 16,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "display_stmt",
      "hits": 56,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "if_stmt",
      "hits": 8,
      "depth": 4,
      "alts": 8
     },
     {
      "id": "level",
      "hits": 73,
      "depth": 4,
      "alts": 3
     },
     {
      "id": "literal",
      "hits": 65,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "move_stmt",
      "hits": 13,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "perform_stmt",
      "hits": 18,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "pic_clause",
      "hits": 73,
      "depth": 4,
      "alts": 5
     },
     {
      "id": "subtract_stmt",
      "hits": 9,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "arith_op",
      "hits": 12,
      "depth": 5,
      "alts": 4
     },
     {
      "id": "condition",
      "hits": 8,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "display_arg",
      "hits": 65,
      "depth": 5,
      "alts": 2
     },
     {
      "id": "expr",
      "hits": 72,
      "depth": 5,
      "alts": 3
     },
     {
      "id": "compare_op",
      "hits": 8,
      "depth": 6,
      "alts": 5
     }
    ],
    "edges": [
     [
      0,
      1
     ],
     [
      1,
      2
     ],
     [
      1,
      3
     ],
     [
      1,
      4
     ],
     [
      2,
      5
     ],
     [
      4,
      6
     ],
     [
      5,
      11
     ],
     [
      5,
      12
     ],
     [
      5,
      15
     ],
     [
      6,
      7
     ],
     [
      6,
      8
     ],
     [
      6,
      9
     ],
     [
      6,
      10
     ],
     [
      6,
      13
     ],
     [
      6,
      14
     ],
     [
      6,
      16
     ],
     [
      7,
      20
     ],
     [
      8,
      17
     ],
     [
      8,
      20
     ],
     [
      9,
      19
     ],
     [
      10,
      6
     ],
     [
      10,
      18
     ],
     [
      13,
      20
     ],
     [
      14,
      6
     ],
     [
      16,
      20
     ],
     [
      18,
      20
     ],
     [
      18,
      21
     ]
    ]
   },
   "export": "downloads/cobol_dsl.zip",
   "id": "cobol_dsl",
   "name": "COBOL",
   "seeds": 5,
   "seed_example": "IDENTIFICATION DIVISION.\nPROGRAM-ID. CALC-PAY.\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 HOURS-WORKED PIC 9(3) VALUE 40 .\n01 PAY-RATE PIC 9(3) VALUE 25 .\n01 GROSS-PAY PIC 9(5) VALUE 0 .\nPROCEDURE DIVISION.\nCOMPUTE GROSS-PAY = HOURS-WORKED * PAY-RATE .\nDISPLAY \"GROSS PAY:\" GROSS-PAY .\nSTOP RUN.",
   "grammar_lines": 33,
   "spec_rules": 16,
   "metrics": {
    "pairs": 315,
    "programs": 63,
    "train": 280,
    "val": 35,
    "skeletons": 398,
    "rejected": 335,
    "acceptance": 15.8,
    "coverage": 98.46,
    "coverage_k": 92.31,
    "min_hits": 3,
    "constructs": 65,
    "alt_coverage": 91.07,
    "precision": 100.0,
    "recall": 92.7,
    "jaccard": 0.4418,
    "shapes": 63,
    "seed_vocab": 89.7,
    "idiom": 100.0,
    "distinct3": 0.4153
   },
   "tasks": {
    "generate": 126,
    "explain": 63,
    "bugfix": 63,
    "complete": 63
   },
   "rejections": {
    "semantic": 317,
    "structural_duplicate": 18
   },
   "bug_kinds": {
    "missing_token": 19,
    "keyword_typo": 14,
    "value_out_of_range": 16,
    "duplicate_name": 3,
    "undeclared_reference": 11
   },
   "constructs": {
    "add_stmt": 6,
    "arith_op": 12,
    "arith_op -> '*'": 5,
    "arith_op -> '+'": 3,
    "arith_op -> '-'": 1,
    "arith_op -> '/'": 3,
    "cobol_program": 63,
    "cobol_program -> data_div": 60,
    "compare_op": 8,
    "compare_op -> '<'": 0,
    "compare_op -> '<='": 2,
    "compare_op -> '='": 2,
    "compare_op -> '>'": 1,
    "compare_op -> '>='": 3,
    "compute_stmt": 16,
    "compute_stmt -> arith_op": 12,
    "condition": 8,
    "data_div": 60,
    "data_item": 73,
    "data_item -> 'VALUE'": 65,
    "data_item -> literal": 65,
    "display_arg": 65,
    "display_arg -> NAME": 32,
    "display_arg -> STRING": 33,
    "display_stmt": 56,
    "expr": 72,
    "expr -> INT": 24,
    "expr -> NAME": 44,
    "expr -> STRING": 4,
    "identification_div": 63,
    "if_stmt": 8,
    "if_stmt -> 'ELSE'": 4,
    "if_stmt -> 'END-IF'": 4,
    "if_stmt -> 'END-IF.'": 4,
    "if_stmt -> 'THEN'": 3,
    "level": 73,
    "level -> '01'": 42,
    "level -> '05'": 24,
    "level -> '77'": 7,
    "literal": 65,
    "literal -> INT": 58,
    "literal -> STRING": 7,
    "move_stmt": 13,
    "perform_stmt": 18,
    "perform_stmt -> 'END-PERFORM'": 4,
    "perform_stmt -> 'END-PERFORM.'": 14,
    "pic_clause": 73,
    "pic_clause -> ')'": 48,
    "pic_clause -> ')V99'": 13,
    "pic_clause -> '9'": 9,
    "pic_clause -> '9('": 57,
    "pic_clause -> 'X'": 3,
    "pic_clause -> 'X('": 4,
    "pic_clause -> INT": 61,
    "procedure_div": 63,
    "start": 63,
    "statement": 126,
    "statement -> add_stmt": 6,
    "statement -> compute_stmt": 16,
    "statement -> display_stmt": 56,
    "statement -> if_stmt": 8,
    "statement -> move_stmt": 13,
    "statement -> perform_stmt": 18,
    "statement -> subtract_stmt": 9,
    "subtract_stmt": 9
   },
   "samples": [
    {
     "task": "generate",
     "style": "beginner",
     "instruction": "I'm new to COBOL. Could you show me how to write a program with PROGRAM-ID `CUSTOMER-REC` that declares `PAY-RATE` (PIC `X`, initial value \"ALICE\"), and whose procedure repeats 39 times: checks whether `1 = 100`: if so it adds `PAY-RATE` to `PAY-RATE`?",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. CUSTOMER-REC .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n05 PAY-RATE PIC X VALUE \"ALICE\" .\nPROCEDURE DIVISION.\nPERFORM 39 TIMES\nIF 1 = 100 ADD PAY-RATE TO PAY-RATE .\nEND-IF END-PERFORM.\nSTOP RUN.",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 9
    },
    {
     "task": "generate",
     "style": "beginner",
     "instruction": "As a COBOL beginner, how would I write a program with PROGRAM-ID `CUSTOMER-REC` that declares `COUNTER` (PIC `X(13)`, initial value \"ALICE\"), and whose procedure displays `COUNTER`; displays `\"STANDARD PRICE\"` and `\"STANDARD PRICE\"`; computes `COUNTER = COUNTER + 100`?",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. CUSTOMER-REC .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 COUNTER PIC X(13) VALUE \"ALICE\" .\nPROCEDURE DIVISION.\nDISPLAY COUNTER .\nDISPLAY \"STANDARD PRICE\" \"STANDARD PRICE\" .\nCOMPUTE COUNTER = COUNTER + 100 .\nSTOP RUN.",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "generate",
     "style": "detailed",
     "instruction": "I need a COBOL program with this behaviour:\n- `GROSS-PAY` (PIC `9`, initial value 20)\n- `HELLO-WORLD` (PIC `X`, initial value \"ALICE\")\n- `ORDER-TOTAL` (PIC `9(1)`, initial value 25)\n- `LOOP-CALC` (PIC `9(5)`, initial value 3)\n- Displays `\"ALICE\"`",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. CUSTOMER-REC .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n05 GROSS-PAY PIC 9 VALUE 20 .\n01 HELLO-WORLD PIC X VALUE \"ALICE\" .\n77 ORDER-TOTAL PIC 9(1) VALUE 25 .\n01 LOOP-CALC PIC 9(5) VALUE 3 .\nPROCEDURE DIVISION.\nDISPLAY \"ALICE\" .\nSTOP RUN.",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 0.909,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "generate",
     "style": "terse",
     "instruction": "Write a COBOL program with PROGRAM-ID `CUSTOMER-REC` that declares `GROSS-PAY` (PIC `9`, initial value 20), `HELLO-WORLD` (PIC `X`, initial value \"ALICE\"), `ORDER-TOTAL` (PIC `9(1)`, initial value 25) and `LOOP-CALC` (PIC `9(5)`, initial value 3), and whose procedure displays `\"ALICE\"`.",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. CUSTOMER-REC .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n05 GROSS-PAY PIC 9 VALUE 20 .\n01 HELLO-WORLD PIC X VALUE \"ALICE\" .\n77 ORDER-TOTAL PIC 9(1) VALUE 25 .\n01 LOOP-CALC PIC 9(5) VALUE 3 .\nPROCEDURE DIVISION.\nDISPLAY \"ALICE\" .\nSTOP RUN.",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "explain",
     "style": "explain",
     "instruction": "Describe the behaviour of the following COBOL program.\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. BALANCE-ORDER .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 CUST-NAME PIC 9(6)V99 VALUE 0 .\nPROCEDURE DIVISION.\nCOMPUTE CUST-NAME = 1 - CUST-NAME .\nSTOP RUN.\n```",
     "response": "This COBOL code is a program with PROGRAM-ID `BALANCE-ORDER` that declares `CUST-NAME` (PIC `9(6)V99`, initial value 0), and whose procedure computes `CUST-NAME = 1 - CUST-NAME`.\n\nStep by step:\n- `CUST-NAME` (PIC `9(6)V99`, initial value 0)\n- Computes `CUST-NAME = 1 - CUST-NAME`",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "explain",
     "style": "explain",
     "instruction": "Describe the behaviour of the following COBOL program.\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. ORDER-CHECK .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n05 GROSS-RATE PIC 9(1) VALUE 40 .\nPROCEDURE DIVISION.\nMOVE \"GROSS PAY:\" TO GROSS-RATE .\nSTOP RUN.\n```",
     "response": "This COBOL code is a program with PROGRAM-ID `ORDER-CHECK` that declares `GROSS-RATE` (PIC `9(1)`, initial value 40), and whose procedure moves `\"GROSS PAY:\"` into `GROSS-RATE`.\n\nStep by step:\n- `GROSS-RATE` (PIC `9(1)`, initial value 40)\n- Moves `\"GROSS PAY:\"` into `GROSS-RATE`",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "bugfix",
     "style": "value_out_of_range",
     "instruction": "Find and fix the bug in this COBOL program. Return the corrected code.\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. HELLO-WORLD .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 HOURS-WORKED PIC 56 VALUE 25 .\nPROCEDURE DIVISION.\nDISPLAY \"STANDARD PRICE\" .\nCOMPUTE HOURS-WORKED = HOURS-WORKED .\nSTOP RUN.\n```",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. HELLO-WORLD .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 HOURS-WORKED PIC 9 VALUE 25 .\nPROCEDURE DIVISION.\nDISPLAY \"STANDARD PRICE\" .\nCOMPUTE HOURS-WORKED = HOURS-WORKED .\nSTOP RUN.",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "value_out_of_range",
     "error": "No terminal matches '5' in the current parser context, at line 5 col 21",
     "ast_depth": 5
    },
    {
     "task": "bugfix",
     "style": "missing_token",
     "instruction": "This COBOL program is rejected with the error \"Unexpected end-of-input. Expected one of: \". Fix it and return the corrected code.\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. ORDER-CHECK .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 GROSS-PAY PIC 9( 6 ) VALUE 25 .\nPROCEDURE DIVISION.\nDISPLAY GROSS-PAY \"HELLO COBOL WORLD\" STOP RUN.\n```",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. ORDER-CHECK .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 GROSS-PAY PIC 9(6) VALUE 25 .\nPROCEDURE DIVISION.\nDISPLAY GROSS-PAY \"HELLO COBOL WORLD\" .\nSTOP RUN.",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "missing_token",
     "error": "Unexpected end-of-input. Expected one of: ",
     "ast_depth": 5
    },
    {
     "task": "bugfix",
     "style": "value_out_of_range",
     "instruction": "Find and fix the bug in this COBOL program. Return the corrected code.\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. ORDER-CHECK .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 HOURS-WORKED PIC 9(7)V99 VALUE 25 .\n05 BALANCE PIC 9(52) VALUE 20 .\nPROCEDURE DIVISION.\nDISPLAY HOURS-WORKED .\nSTOP RUN.\n```",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. ORDER-CHECK .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 HOURS-WORKED PIC 9(7)V99 VALUE 25 .\n05 BALANCE PIC 9(16) VALUE 20 .\nPROCEDURE DIVISION.\nDISPLAY HOURS-WORKED .\nSTOP RUN.",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 0.857,
     "bug_kind": "value_out_of_range",
     "error": "[value_range] pic_clause value 52.0 out of range [1, 30]",
     "ast_depth": 5
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following COBOL program so that it is a program with PROGRAM-ID `LOOP-COUNTER` that declares `LOOP-WORKED` (PIC `9(3)V99`, initial value 25) and `CUST-NAME` (PIC `9`), and whose procedure displays `CUST-NAME`.\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. LOOP-COUNTER .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n```",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. LOOP-COUNTER .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 LOOP-WORKED PIC 9(3)V99 VALUE 25 .\n77 CUST-NAME PIC 9 .\nPROCEDURE DIVISION.\nDISPLAY CUST-NAME .\nSTOP RUN.",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following COBOL program so that it is a program with PROGRAM-ID `CUSTOMER-REC`, and whose procedure repeats 5 times: displays `\"DISCOUNT APPLIED\"`; repeats 4 times: displays `\"GROSS PAY:\"`; displays `\"HELLO COBOL WORLD\"`.\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. CUSTOMER-REC .\nPROCEDURE DIVISION.\n```",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. CUSTOMER-REC .\nPROCEDURE DIVISION.\nPERFORM 5 TIMES\nDISPLAY \"DISCOUNT APPLIED\" .\nPERFORM 4 TIMES\nDISPLAY \"GROSS PAY:\" .\nDISPLAY \"HELLO COBOL WORLD\" .\nEND-PERFORM.\nEND-PERFORM STOP RUN.",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 9
    }
   ]
  },
  {
   "graph": {
    "nodes": [
     {
      "id": "start",
      "hits": 102,
      "depth": 0,
      "alts": 1
     },
     {
      "id": "sql_stmt",
      "hits": 102,
      "depth": 1,
      "alts": 4
     },
     {
      "id": "delete_stmt",
      "hits": 6,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "insert_stmt",
      "hits": 26,
      "depth": 2,
      "alts": 4
     },
     {
      "id": "select_stmt",
      "hits": 51,
      "depth": 2,
      "alts": 32
     },
     {
      "id": "update_stmt",
      "hits": 19,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "group_clause",
      "hits": 26,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "join_clause",
      "hits": 26,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "limit_clause",
      "hits": 27,
      "depth": 3,
      "alts": 1
     },
     {
      "id": "order_clause",
      "hits": 27,
      "depth": 3,
      "alts": 3
     },
     {
      "id": "select_list",
      "hits": 51,
      "depth": 3,
      "alts": 3
     },
     {
      "id": "value",
      "hits": 154,
      "depth": 3,
      "alts": 3
     },
     {
      "id": "where_clause",
      "hits": 52,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "col_item",
      "hits": 118,
      "depth": 4,
      "alts": 5
     },
     {
      "id": "condition",
      "hits": 63,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "agg_fn",
      "hits": 35,
      "depth": 5,
      "alts": 5
     },
     {
      "id": "comp_op",
      "hits": 63,
      "depth": 5,
      "alts": 6
     }
    ],
    "edges": [
     [
      0,
      1
     ],
     [
      1,
      2
     ],
     [
      1,
      3
     ],
     [
      1,
      4
     ],
     [
      1,
      5
     ],
     [
      2,
      12
     ],
     [
      3,
      11
     ],
     [
      4,
      6
     ],
     [
      4,
      7
     ],
     [
      4,
      8
     ],
     [
      4,
      9
     ],
     [
      4,
      10
     ],
     [
      4,
      12
     ],
     [
      5,
      11
     ],
     [
      5,
      12
     ],
     [
      10,
      13
     ],
     [
      12,
      14
     ],
     [
      13,
      15
     ],
     [
      14,
      11
     ],
     [
      14,
      16
     ]
    ]
   },
   "export": "downloads/sql_dsl.zip",
   "id": "sql_dsl",
   "name": "SQL",
   "seeds": 5,
   "seed_example": "SELECT department , COUNT ( * ) AS total_emp , AVG ( salary ) AS avg_sal FROM employees GROUP BY department ORDER BY total_emp DESC ;",
   "grammar_lines": 25,
   "spec_rules": 3,
   "metrics": {
    "pairs": 500,
    "programs": 102,
    "train": 445,
    "val": 55,
    "skeletons": 160,
    "rejected": 58,
    "acceptance": 63.7,
    "coverage": 100.0,
    "coverage_k": 96.61,
    "min_hits": 3,
    "constructs": 59,
    "alt_coverage": 91.03,
    "precision": 100.0,
    "recall": 84.2,
    "jaccard": 0.1998,
    "shapes": 102,
    "seed_vocab": 98.1,
    "idiom": 100.0,
    "distinct3": 0.5325
   },
   "tasks": {
    "generate": 204,
    "explain": 102,
    "bugfix": 102,
    "complete": 92
   },
   "rejections": {
    "semantic": 24,
    "unrealistic_size": 6,
    "structural_duplicate": 28
   },
   "bug_kinds": {
    "missing_token": 42,
    "keyword_typo": 44,
    "value_out_of_range": 16
   },
   "constructs": {
    "agg_fn": 35,
    "agg_fn -> 'AVG'": 6,
    "agg_fn -> 'COUNT'": 19,
    "agg_fn -> 'MAX'": 6,
    "agg_fn -> 'MIN'": 2,
    "agg_fn -> 'SUM'": 2,
    "col_item": 118,
    "col_item -> '('": 35,
    "col_item -> ')'": 35,
    "col_item -> '*'": 10,
    "col_item -> 'AS'": 26,
    "col_item -> NAME": 116,
    "col_item -> agg_fn": 35,
    "comp_op": 63,
    "comp_op -> '!='": 8,
    "comp_op -> '<'": 7,
    "comp_op -> '<='": 3,
    "comp_op -> '='": 16,
    "comp_op -> '>'": 9,
    "comp_op -> '>='": 20,
    "condition": 63,
    "delete_stmt": 6,
    "delete_stmt -> where_clause": 6,
    "group_clause": 26,
    "group_clause -> repeat(',' NAME)": 11,
    "insert_stmt": 26,
    "insert_stmt -> repeat(',' NAME)": 21,
    "insert_stmt -> repeat(',' value)": 20,
    "join_clause": 26,
    "join_clause -> 'INNER'": 19,
    "join_clause -> 'LEFT'": 7,
    "limit_clause": 27,
    "order_clause": 27,
    "order_clause -> 'ASC'": 13,
    "order_clause -> 'DESC'": 11,
    "select_list": 51,
    "select_list -> '*'": 9,
    "select_list -> col_item": 42,
    "select_list -> repeat(',' col_item)": 34,
    "select_stmt": 51,
    "select_stmt -> group_clause": 26,
    "select_stmt -> join_clause": 26,
    "select_stmt -> limit_clause": 27,
    "select_stmt -> order_clause": 27,
    "select_stmt -> where_clause": 30,
    "sql_stmt": 102,
    "sql_stmt -> delete_stmt": 6,
    "sql_stmt -> insert_stmt": 26,
    "sql_stmt -> select_stmt": 51,
    "sql_stmt -> update_stmt": 19,
    "start": 102,
    "update_stmt": 19,
    "update_stmt -> where_clause": 16,
    "value": 154,
    "value -> INT": 69,
    "value -> NAME": 18,
    "value -> STRING": 67,
    "where_clause": 52,
    "where_clause -> repeat('AND' 'OR' condition)": 11
   },
   "samples": [
    {
     "task": "generate",
     "style": "terse",
     "instruction": "Create a SQL query that selects `(*) AS customers.name, salary, customers.name, email` from the table `orders.amount`, inner joined with `customers` on `customers.id = orders.customer_id`, sorted by `action_employees ASC`, returning at most 50 rows.",
     "response": "SELECT COUNT ( * ) AS customers.name , salary , customers.name , email FROM orders.amount INNER JOIN customers ON customers.id = orders.customer_id ORDER BY action_employees ASC LIMIT 50 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "generate",
     "style": "expert",
     "instruction": "SQL: implement a query that selects `id, COUNT (users) AS avg_sal` from the table `employees`, left joined with `customers` on `orders.customer_id = orders.customer_id`, keeping only rows where `failed_attempts < 'locked' AND avg_salary < 42`, sorted by `name ASC`, returning at most 275 rows. Return only the code.",
     "response": "SELECT id , COUNT ( users ) AS avg_sal FROM employees LEFT JOIN customers ON orders.customer_id = orders.customer_id WHERE failed_attempts < 'locked' AND avg_salary < 42 ORDER BY name ASC LIMIT 275 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "generate",
     "style": "expert",
     "instruction": "SQL: implement a query that selects `(orders.id) AS avg_sal, COUNT (id_emp) AS avg_sal` from the table `employees`, inner joined with `customers` on `accounts_sal = orders.id`, keeping only rows where `orders.amount != department_customers`, sorted by `total_emp DESC`, returning at most 50 rows. Return only the code.",
     "response": "SELECT MAX ( orders.id ) AS avg_sal , COUNT ( id_emp ) AS avg_sal FROM employees INNER JOIN customers ON accounts_sal = orders.id WHERE orders.amount != department_customers ORDER BY total_emp DESC LIMIT 50 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "generate",
     "style": "expert",
     "instruction": "SQL: implement a query that selects `avg_sal, department, COUNT (*) AS id` from the table `employees`, inner joined with `user_name` on `accounts_logs = salary_action`, keeping only rows where `status >= 'active'`, grouped by `failed_attempts`. Return only the code.",
     "response": "SELECT avg_sal , department , COUNT ( * ) AS id FROM employees INNER JOIN user_name ON accounts_logs = salary_action WHERE status >= 'active' GROUP BY failed_attempts ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "explain",
     "style": "explain",
     "instruction": "Describe the behaviour of the following SQL statement.\n```\nSELECT MIN ( user_id ) , avg_failed FROM users INNER JOIN customers ON customers.id = customers.id WHERE orders.amount >= 5 GROUP BY department ORDER BY name ;\n```",
     "response": "This SQL code is a query that selects `(user_id), avg_failed` from the table `users`, inner joined with `customers` on `customers.id = customers.id`, keeping only rows where `orders.amount >= 5`, grouped by `department`, sorted by `name`.\n\nStep by step:\n- Inner joined with `customers` on `customers.id = customers.id`\n- `5`",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "explain",
     "style": "explain",
     "instruction": "Describe the behaviour of the following SQL statement.\n```\nINSERT INTO status_email ( customers , orders.amount , user_id , salary , action , action ) VALUES ( 'locked' , 'active' , 'active' , 'locked' , 5 ) ;\n```",
     "response": "This SQL code is a statement that inserts into the table `status_email` the columns `customers, orders.amount, user_id, salary, action, action` with the values `'locked'`, `'active'`, `'active'`, `'locked'` and `5`.\n\nStep by step:\n- `'locked'`\n- `'active'`\n- `'active'`\n- `'locked'`\n- `5`",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 3
    },
    {
     "task": "bugfix",
     "style": "missing_token",
     "instruction": "This SQL statement is rejected with the error \"No terminal matches ''' in the current parser context, at line 1 col 157\". Fix it and return the corrected code.\n```\nSELECT id , orders.id , MAX ( department ) AS customers.name , user_id FROM orders LEFT JOIN customers ON customers.id = customers.id WHERE failed_attempts 'locked' GROUP BY department ;\n```",
     "response": "SELECT id , orders.id , MAX ( department ) AS customers.name , user_id FROM orders LEFT JOIN customers ON customers.id = customers.id WHERE failed_attempts > 'locked' GROUP BY department ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "missing_token",
     "error": "No terminal matches ''' in the current parser context, at line 1 col 157",
     "ast_depth": 5
    },
    {
     "task": "bugfix",
     "style": "value_out_of_range",
     "instruction": "This SQL statement is rejected with the error \"[value_range] limit_clause value 1046.0 out of range [1, 1000]\". Fix it and return the corrected code.\n```\nSELECT COUNT ( * ) AS customers.name , salary , customers.name , email FROM orders.amount INNER JOIN customers ON customers.id = orders.customer_id ORDER BY action_employees ASC LIMIT 1046 ;\n```",
     "response": "SELECT COUNT ( * ) AS customers.name , salary , customers.name , email FROM orders.amount INNER JOIN customers ON customers.id = orders.customer_id ORDER BY action_employees ASC LIMIT 50 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 0.889,
     "bug_kind": "value_out_of_range",
     "error": "[value_range] limit_clause value 1046.0 out of range [1, 1000]",
     "ast_depth": 5
    },
    {
     "task": "bugfix",
     "style": "missing_token",
     "instruction": "This SQL statement is rejected with the error \"Unexpected end-of-input. Expected one of: \". Fix it and return the corrected code.\n```\nSELECT total_emp , customers.name , MAX ( orders.id ) AS avg_sal FROM customers_logs LEFT JOIN customers ON orders.amount = accounts_id ORDER BY name ASC\n```",
     "response": "SELECT total_emp , customers.name , MAX ( orders.id ) AS avg_sal FROM customers_logs LEFT JOIN customers ON orders.amount = accounts_id ORDER BY name ASC ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "missing_token",
     "error": "Unexpected end-of-input. Expected one of: ",
     "ast_depth": 5
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following SQL statement so that it is a query that selects `total_emp, customers.name, MAX (orders.id) AS avg_sal` from the table `customers_logs`, left joined with `customers` on `orders.amount = accounts_id`, sorted by `name ASC`.\n```\nSELECT total_emp , customers.name , MAX ( orders.id ) AS avg_sal FROM customers_logs LEFT JOIN customers\n```",
     "response": "SELECT total_emp , customers.name , MAX ( orders.id ) AS avg_sal FROM customers_logs LEFT JOIN customers ON orders.amount = accounts_id ORDER BY name ASC ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following SQL statement so that it is a query that selects `id, orders.id, MAX (department) AS customers.name, user_id` from the table `orders`, left joined with `customers` on `customers.id = customers.id`, keeping only rows where `failed_attempts > 'locked'`, grouped by `department`.\n```\nSELECT id , orders.id , MAX ( department ) AS customers.name\n```",
     "response": "SELECT id , orders.id , MAX ( department ) AS customers.name , user_id FROM orders LEFT JOIN customers ON customers.id = customers.id WHERE failed_attempts > 'locked' GROUP BY department ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    }
   ]
  },
  {
   "graph": {
    "nodes": [
     {
      "id": "start",
      "hits": 65,
      "depth": 0,
      "alts": 1
     },
     {
      "id": "workflow",
      "hits": 66,
      "depth": 1,
      "alts": 2
     },
     {
      "id": "workflow_body",
      "hits": 473,
      "depth": 2,
      "alts": 4
     },
     {
      "id": "notify_block",
      "hits": 95,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "step_block",
      "hits": 237,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "trigger_block",
      "hits": 10,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "var_decl",
      "hits": 131,
      "depth": 3,
      "alts": 1
     },
     {
      "id": "expr",
      "hits": 225,
      "depth": 4,
      "alts": 7
     },
     {
      "id": "notify_body",
      "hits": 202,
      "depth": 4,
      "alts": 5
     },
     {
      "id": "notify_channel",
      "hits": 95,
      "depth": 4,
      "alts": 4
     },
     {
      "id": "step_body",
      "hits": 347,
      "depth": 4,
      "alts": 6
     },
     {
      "id": "step_ref",
      "hits": 7,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "trigger_event",
      "hits": 10,
      "depth": 4,
      "alts": 3
     },
     {
      "id": "action_stmt",
      "hits": 146,
      "depth": 5,
      "alts": 2
     },
     {
      "id": "call_stmt",
      "hits": 28,
      "depth": 5,
      "alts": 2
     },
     {
      "id": "condition_stmt",
      "hits": 13,
      "depth": 5,
      "alts": 4
     },
     {
      "id": "func_call",
      "hits": 6,
      "depth": 5,
      "alts": 2
     },
     {
      "id": "log_stmt",
      "hits": 92,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "message_trigger",
      "hits": 2,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "retry_stmt",
      "hits": 61,
      "depth": 5,
      "alts": 2
     },
     {
      "id": "schedule_trigger",
      "hits": 5,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "var_assign",
      "hits": 7,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "var_ref",
      "hits": 26,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "webhook_trigger",
      "hits": 3,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "arg_list",
      "hits": 66,
      "depth": 6,
      "alts": 2
     },
     {
      "id": "condition",
      "hits": 13,
      "depth": 6,
      "alts": 2
     },
     {
      "id": "else_clause",
      "hits": 6,
      "depth": 6,
      "alts": 2
     },
     {
      "id": "compare_op",
      "hits": 5,
      "depth": 7,
      "alts": 6
     }
    ],
    "edges": [
     [
      0,
      1
     ],
     [
      1,
      2
     ],
     [
      2,
      3
     ],
     [
      2,
      4
     ],
     [
      2,
      5
     ],
     [
      2,
      6
     ],
     [
      3,
      8
     ],
     [
      3,
      9
     ],
     [
      4,
      10
     ],
     [
      5,
      11
     ],
     [
      5,
      12
     ],
     [
      6,
      7
     ],
     [
      7,
      16
     ],
     [
      7,
      22
     ],
     [
      10,
      13
     ],
     [
      10,
      14
     ],
     [
      10,
      15
     ],
     [
      10,
      17
     ],
     [
      10,
      19
     ],
     [
      10,
      21
     ],
     [
      12,
      18
     ],
     [
      12,
      20
     ],
     [
      12,
      23
     ],
     [
      13,
      24
     ],
     [
      14,
      24
     ],
     [
      15,
      10
     ],
     [
      15,
      25
     ],
     [
      15,
      26
     ],
     [
      16,
      24
     ],
     [
      19,
      10
     ],
     [
      21,
      7
     ],
     [
      24,
      7
     ],
     [
      25,
      7
     ],
     [
      25,
      27
     ],
     [
      26,
      10
     ]
    ]
   },
   "export": "downloads/workflow_dsl.zip",
   "id": "workflow_dsl",
   "name": "WorkflowDSL",
   "seeds": 8,
   "seed_example": "workflow user_onboarding {\n  var welcome_msg = \"Welcome to the platform\" ;\n  var max_retries = 3 ;\n\n  on webhook ( \"/api/hooks/user-created\" ) {\n    run send_welcome ;\n    run setup_account ;\n  }\n\n  step send_welcome {\n    action notify_team ( welcome_msg ) ;\n    log \"Welcome email sent\" ;\n  }\n\n  step setup_account {\n    action validate_input ( ) ;\n    retry 3 times {\n      action process_logs ( ) ;\n    }\n    if ( max_retries > 1 ) {\n      action cache_result ( ) ;\n    } else {\n      log \"Retries exhausted\" ;\n    }\n  }\n\n  notify slack {\n    to \"#onboarding-alerts\" ;\n    message \"New user onboarded successfully\" ;\n    on_success ;\n  }\n}",
   "grammar_lines": 55,
   "spec_rules": 7,
   "metrics": {
    "pairs": 325,
    "programs": 65,
    "train": 290,
    "val": 35,
    "skeletons": 485,
    "rejected": 420,
    "acceptance": 13.4,
    "coverage": 94.81,
    "coverage_k": 90.79,
    "min_hits": 3,
    "constructs": 77,
    "alt_coverage": 92.86,
    "precision": 100.0,
    "recall": 98.4,
    "jaccard": 0.2568,
    "shapes": 65,
    "seed_vocab": 97.8,
    "idiom": 100.0,
    "distinct3": 0.3773
   },
   "tasks": {
    "generate": 130,
    "explain": 65,
    "bugfix": 65,
    "complete": 65
   },
   "rejections": {
    "semantic": 350,
    "unrealistic_size": 70
   },
   "bug_kinds": {
    "missing_token": 14,
    "keyword_typo": 20,
    "value_out_of_range": 9,
    "duplicate_name": 16,
    "undeclared_reference": 6
   },
   "constructs": {
    "action_stmt": 146,
    "action_stmt -> arg_list": 60,
    "arg_list": 66,
    "arg_list -> repeat(',' expr)": 3,
    "call_stmt": 28,
    "call_stmt -> arg_list": 2,
    "compare_op": 5,
    "compare_op -> '!='": 0,
    "compare_op -> '<'": 0,
    "compare_op -> '<='": 0,
    "compare_op -> '=='": 1,
    "compare_op -> '>'": 4,
    "compare_op -> '>='": 0,
    "condition": 13,
    "condition -> compare_op": 5,
    "condition_stmt": 13,
    "condition_stmt -> else_clause": 6,
    "condition_stmt -> repeat(step_body)": 9,
    "else_clause": 6,
    "else_clause -> repeat(step_body)": 4,
    "expr": 225,
    "expr -> 'false'": 16,
    "expr -> 'true'": 25,
    "expr -> ESCAPED_STRING": 77,
    "expr -> FLOAT": 18,
    "expr -> INT": 57,
    "expr -> func_call": 6,
    "expr -> var_ref": 26,
    "func_call": 6,
    "func_call -> arg_list": 4,
    "log_stmt": 92,
    "message_trigger": 2,
    "notify_block": 95,
    "notify_block -> repeat(notify_body)": 81,
    "notify_body": 202,
    "notify_body -> 'message'": 35,
    "notify_body -> 'on_failure'": 44,
    "notify_body -> 'on_success'": 54,
    "notify_body -> 'subject'": 23,
    "notify_body -> 'to'": 46,
    "notify_body -> ESCAPED_STRING": 104,
    "notify_channel": 95,
    "notify_channel -> 'email'": 31,
    "notify_channel -> 'pagerduty'": 20,
    "notify_channel -> 'slack'": 31,
    "notify_channel -> 'webhook'": 13,
    "retry_stmt": 61,
    "retry_stmt -> repeat(step_body)": 27,
    "schedule_trigger": 5,
    "start": 65,
    "step_block": 237,
    "step_block -> repeat(step_body)": 168,
    "step_body": 347,
    "step_body -> action_stmt": 146,
    "step_body -> call_stmt": 28,
    "step_body -> condition_stmt": 13,
    "step_body -> log_stmt": 92,
    "step_body -> retry_stmt": 61,
    "step_body -> var_assign": 7,
    "step_ref": 7,
    "trigger_block": 10,
    "trigger_block -> repeat(step_ref)": 4,
    "trigger_event": 10,
    "trigger_event -> message_trigger": 2,
    "trigger_event -> schedule_trigger": 5,
    "trigger_event -> webhook_trigger": 3,
    "var_assign": 7,
    "var_decl": 131,
    "var_ref": 26,
    "webhook_trigger": 3,
    "workflow": 66,
    "workflow -> repeat(workflow_body)": 66,
    "workflow_body": 473,
    "workflow_body -> notify_block": 95,
    "workflow_body -> step_block": 237,
    "workflow_body -> trigger_block": 10,
    "workflow_body -> var_decl": 131
   },
   "samples": [
    {
     "task": "generate",
     "style": "terse",
     "instruction": "In WorkflowDSL, write a workflow named `log_aggregator` that defines the step `profile_data`, which calls the action `cache_result`; calls the action `notify_team`; defines the step `evaluate_model`, which calls the action `cache_result` with `true`; sends a notification via pagerduty (`on_failure`, `subject` \"Timeout OK\", `message` \"Payment Processed\", `to` \"API sync complete\", `to` \"#ml-ops\" and `on_success`); defines the step `send_receipt`.",
     "response": "workflow log_aggregator {\n  step profile_data {\n    action cache_result ( ) ;\n    action notify_team ( ) ;\n  }\n  step evaluate_model {\n    action cache_result ( true ) ;\n  }\n  notify pagerduty {\n    on_failure ;\n    subject \"Timeout OK\" ;\n    message \"Payment Processed\" ;\n    to \"API sync complete\" ;\n    to \"#ml-ops\" ;\n    on_success ;\n  }\n  step send_receipt {\n  }\n}",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 7
    },
    {
     "task": "generate",
     "style": "terse",
     "instruction": "In WorkflowDSL, write a workflow named `data_quality_check` that declares the variable `dataset` = `\"orders\"`; declares the variable `payment_service` = `500`; declares the variable `retention_days` = `0`; defines the step `filter_rows`, which retries up to 10 times: calls `model_name.dest_store`; calls the action `threshold` with `0.85`; logs \"Welcome email sent\"; declares the variable `check_store` = `0.85`.",
     "response": "workflow data_quality_check {\n  var dataset = \"orders\" ;\n  var payment_service = 500 ;\n  var retention_days = 0 ;\n  step filter_rows {\n    retry 10 times {\n      call model_name . dest_store ( ) ;\n    }\n    action threshold ( 0.85 ) ;\n    log \"Welcome email sent\" ;\n  }\n  var check_store = 0.85 ;\n}",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 7
    },
    {
     "task": "generate",
     "style": "detailed",
     "instruction": "Write a WorkflowDSL workflow that meets the following requirements:\n- Declares the variable `table_name` = `30`\n- Defines the step `paginate_source`, which retries up to 2 times; calls the action `process_logs` with `0.85`; calls the action `cache_result`; logs \"#incident-response\"; checks whether `table_name > \"Welcome email sent\"` and if so calls `daily_etl.user_onboarding` with `\"USD\"`",
     "response": "workflow payment_processor {\n  var table_name = 30 ;\n  step paginate_source {\n    retry 2 times {\n    }\n    action process_logs ( 0.85 ) ;\n    action cache_result ( ) ;\n    log \"#incident-response\" ;\n    if ( table_name > \"Welcome email sent\" ) {\n      call daily_etl . user_onboarding ( \"USD\" ) ;\n    }\n  }\n}",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 0.923,
     "bug_kind": null,
     "error": null,
     "ast_depth": 9
    },
    {
     "task": "generate",
     "style": "terse",
     "instruction": "In WorkflowDSL, write a workflow named `log_aggregator` that declares the variable `welcome_msg` = `\"Welcome to the platform\"`; declares the variable `processor_store` = `\"customer_events\"`; declares the variable `timeout_secs` = `30`; defines the step `send_welcome`, which retries up to 9 times: retries up to 7 times; defines the step `validate_payment`, which calls the action `transform_payload` with `timeout_secs`; declares the variable `dataset` = `\"fraud_detector_v2\"`.",
     "response": "workflow log_aggregator {\n  var welcome_msg = \"Welcome to the platform\" ;\n  var processor_store = \"customer_events\" ;\n  var timeout_secs = 30 ;\n  step send_welcome {\n    retry 9 times {\n      retry 7 times {\n      }\n    }\n  }\n  step validate_payment {\n    action transform_payload ( timeout_secs ) ;\n  }\n  var dataset = \"fraud_detector_v2\" ;\n}",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 8
    },
    {
     "task": "explain",
     "style": "explain",
     "instruction": "Explain what this WorkflowDSL code does:\n```\nworkflow daily_etl {\n  var welcome_msg = 1 ;\n  step setup_account {\n    action compute_hash ( true , true ) ;\n  }\n  step api_name {\n    if ( 30 > welcome_msg ) {\n      call data_quality_check . fetch_data ( ) ;\n    }\n  }\n  step fetch_data {\n    retry 1 times {\n      check_counts = true ;\n    }\n    action retention_msg ( welcome_msg ) ;\n  }\n}\n```",
     "response": "This WorkflowDSL code is a workflow named `daily_etl` that declares the variable `welcome_msg` = `1`; defines the step `setup_account`, which calls the action `compute_hash` with `true, true`; defines the step `api_name`, which checks whether `30 > welcome_msg` and if so calls `data_quality_check.fetch_data`; defines the step `fetch_data`, which retries up to 1 times: sets `check_counts` to `true`; calls the action `retention_msg` with `welcome_msg`.\n\nStep by step:\n- Declares the variable `welcome_msg` = `1`\n- Defines the step `setup_account`, which calls the action `compute_hash` with `true, true`\n- Defines the step `api_name`, which checks whether `30 > welcome_msg` and if so calls `data_quality_check.fetch_data`\n- Defines the step `fetch_data`, which retries up to 1 times: sets `check_counts` to `true`; calls the action `retention_msg` with `welcome_msg`",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 8
    },
    {
     "task": "explain",
     "style": "explain",
     "instruction": "Describe the behaviour of the following WorkflowDSL workflow.\n```\nworkflow user_onboarding {\n  step escalate {\n    action triage_records ( ) ;\n    action store_event ( ) ;\n  }\n  step send_welcome {\n    call notify_team . extract_event ( ) ;\n    log \"Fetched page\" ;\n    action validate_input ( ) ;\n    log \"Timeout OK\" ;\n    action cache_result ( false ) ;\n    log \"Charge attempted\" ;\n  }\n  var model_name = 30 ;\n}\n```",
     "response": "This WorkflowDSL code is a workflow named `user_onboarding` that defines the step `escalate`, which calls the action `triage_records`; calls the action `store_event`; defines the step `send_welcome`, which calls `notify_team.extract_event`; logs \"Fetched page\"; calls the action `validate_input`; logs \"Timeout OK\"; calls the action `cache_result` with `false`; logs \"Charge attempted\"; declares the variable `model_name` = `30`.\n\nStep by step:\n- Defines the step `escalate`, which calls the action `triage_records`; calls the action `store_event`\n- Defines the step `send_welcome`, which calls `notify_team.extract_event`; logs \"Fetched page\"; calls the action `validate_input`; logs \"Timeout OK\"; calls the action `cache_result` with `false`; logs \"Charge attempted\"\n- Declares the variable `model_name` = `30`",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 7
    },
    {
     "task": "bugfix",
     "style": "duplicate_name",
     "instruction": "Find and fix the bug in this WorkflowDSL workflow. Return the corrected code.\n```\nworkflow user_onboarding {\n  step escalate {\n    action triage_records ( ) ;\n    action store_event ( ) ;\n  }\n  step escalate {\n    call notify_team . extract_event ( ) ;\n    log \"Fetched page\" ;\n    action validate_input ( ) ;\n    log \"Timeout OK\" ;\n    action cache_result ( false ) ;\n    log \"Charge attempted\" ;\n  }\n  var model_name = 30 ;\n}\n```",
     "response": "workflow user_onboarding {\n  step escalate {\n    action triage_records ( ) ;\n    action store_event ( ) ;\n  }\n  step send_welcome {\n    call notify_team . extract_event ( ) ;\n    log \"Fetched page\" ;\n    action validate_input ( ) ;\n    log \"Timeout OK\" ;\n    action cache_result ( false ) ;\n    log \"Charge attempted\" ;\n  }\n  var model_name = 30 ;\n}",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 0.929,
     "bug_kind": "duplicate_name",
     "error": "[unique_names] Duplicate step_block name: 'escalate'",
     "ast_depth": 7
    },
    {
     "task": "bugfix",
     "style": "missing_token",
     "instruction": "This WorkflowDSL workflow is rejected with the error \"No terminal matches '}' in the current parser context, at line 10 col 30\". Fix it and return the corrected code.\n```\nworkflow data_quality_check {\n  var dataset = \"orders\" ;\n  var payment_service = 500 ;\n  var retention_days = 0 ;\n  step filter_rows {\n    retry 10 times {\n      call model_name . dest_store ( ) ;\n    }\n    action threshold ( 0.85 ) ;\n    log \"Welcome email sent\" }\n    var check_store = 0.85 ;\n  }\n```",
     "response": "workflow data_quality_check {\n  var dataset = \"orders\" ;\n  var payment_service = 500 ;\n  var retention_days = 0 ;\n  step filter_rows {\n    retry 10 times {\n      call model_name . dest_store ( ) ;\n    }\n    action threshold ( 0.85 ) ;\n    log \"Welcome email sent\" ;\n  }\n  var check_store = 0.85 ;\n}",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "missing_token",
     "error": "No terminal matches '}' in the current parser context, at line 10 col 30",
     "ast_depth": 7
    },
    {
     "task": "bugfix",
     "style": "value_out_of_range",
     "instruction": "Find and fix the bug in this WorkflowDSL workflow. Return the corrected code.\n```\nworkflow cache_result {\n  step check_counts {\n    log \"Data fetched\" ;\n    retry 3 times {\n    }\n  }\n  step transform_step {\n    retry 51 times {\n      log \"Profiling done\" ;\n    }\n  }\n  notify email {\n    on_success ;\n    subject \"Payment Processed\" ;\n    on_failure ;\n    message \"Payment pipeline failure\" ;\n    to \"data-team@company.com\" ;\n  }\n  var currency = 10 ;\n  var aggregate_page = 3 ;\n}\n```",
     "response": "workflow cache_result {\n  step check_counts {\n    log \"Data fetched\" ;\n    retry 3 times {\n    }\n  }\n  step transform_step {\n    retry 4 times {\n      log \"Profiling done\" ;\n    }\n  }\n  notify email {\n    on_success ;\n    subject \"Payment Processed\" ;\n    on_failure ;\n    message \"Payment pipeline failure\" ;\n    to \"data-team@company.com\" ;\n  }\n  var currency = 10 ;\n  var aggregate_page = 3 ;\n}",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 0.923,
     "bug_kind": "value_out_of_range",
     "error": "[value_range] retry_stmt value 51.0 out of range [1, 10]",
     "ast_depth": 7
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following WorkflowDSL workflow so that it is a workflow named `data_quality_check` that declares the variable `dataset` = `\"orders\"`; declares the variable `payment_service` = `500`; declares the variable `retention_days` = `0`; defines the step `filter_rows`, which retries up to 10 times: calls `model_name.dest_store`; calls the action `threshold` with `0.85`; logs \"Welcome email sent\"; declares the variable `check_store` = `0.85`.\n```\nworkflow data_quality_check {\n  var dataset = \"orders\" ;\n  var payment_service = 500 ;\n  var retention_days = 0 ;\n```",
     "response": "workflow data_quality_check {\n  var dataset = \"orders\" ;\n  var payment_service = 500 ;\n  var retention_days = 0 ;\n  step filter_rows {\n    retry 10 times {\n      call model_name . dest_store ( ) ;\n    }\n    action threshold ( 0.85 ) ;\n    log \"Welcome email sent\" ;\n  }\n  var check_store = 0.85 ;\n}",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 7
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following WorkflowDSL workflow so that it is a workflow named `user_extract` that declares the variable `timeout_secs` = `\"critical\"`; defines the step `fetch_table`, which calls the action `card_notify` with `true`; checks whether `timeout_secs == timeout_secs` and if so sets `log_bucket` to `5`; defines the step `archive_logs`, which checks whether `1` and if so calls the action `batch_size`; otherwise calls the action `emit_event`; sets `table_name` to `7`.\n```\nworkflow user_extract {\n  var timeout_secs = \"critical\" ;\n  step fetch_table {\n    action card_notify ( true ) ;\n    if ( timeout_secs == timeout_secs ) {\n      log_bucket = 5 ;\n    }\n  }\n  step archive_logs {\n    if ( 1 ) {\n      action batch_size ( ) ;\n```",
     "response": "workflow user_extract {\n  var timeout_secs = \"critical\" ;\n  step fetch_table {\n    action card_notify ( true ) ;\n    if ( timeout_secs == timeout_secs ) {\n      log_bucket = 5 ;\n    }\n  }\n  step archive_logs {\n    if ( 1 ) {\n      action batch_size ( ) ;\n    }\n    else {\n      action emit_event ( ) ;\n      table_name = 7 ;\n    }\n  }\n}",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 9
    }
   ]
  },
  {
   "graph": {
    "nodes": [
     {
      "id": "start",
      "hits": 115,
      "depth": 0,
      "alts": 2
     },
     {
      "id": "query",
      "hits": 167,
      "depth": 1,
      "alts": 128
     },
     {
      "id": "from_clause",
      "hits": 167,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "group_clause",
      "hits": 79,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "having_clause",
      "hits": 78,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "join_clause",
      "hits": 75,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "limit_clause",
      "hits": 82,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "order_clause",
      "hits": 89,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "select_clause",
      "hits": 167,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "where_clause",
      "hits": 91,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "with_clause",
      "hits": 44,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "column_list",
      "hits": 167,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "condition",
      "hits": 369,
      "depth": 3,
      "alts": 9
     },
     {
      "id": "cte_def",
      "hits": 47,
      "depth": 3,
      "alts": 1
     },
     {
      "id": "expr",
      "hits": 1531,
      "depth": 3,
      "alts": 6
     },
     {
      "id": "join_type",
      "hits": 75,
      "depth": 3,
      "alts": 5
     },
     {
      "id": "offset_clause",
      "hits": 8,
      "depth": 3,
      "alts": 1
     },
     {
      "id": "order_item",
      "hits": 92,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "select_modifier",
      "hits": 21,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "table_ref",
      "hits": 242,
      "depth": 3,
      "alts": 3
     },
     {
      "id": "agg_expr",
      "hits": 180,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "alias",
      "hits": 302,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "arith_op",
      "hits": 40,
      "depth": 4,
      "alts": 4
     },
     {
      "id": "column_expr",
      "hits": 422,
      "depth": 4,
      "alts": 3
     },
     {
      "id": "column_ref",
      "hits": 916,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "compare_op",
      "hits": 157,
      "depth": 4,
      "alts": 7
     },
     {
      "id": "func_expr",
      "hits": 97,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "literal",
      "hits": 250,
      "depth": 4,
      "alts": 6
     },
     {
      "id": "logical_op",
      "hits": 40,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "order_dir",
      "hits": 87,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "value_list",
      "hits": 29,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "agg_arg",
      "hits": 180,
      "depth": 5,
      "alts": 2
     },
     {
      "id": "agg_func",
      "hits": 180,
      "depth": 5,
      "alts": 5
     },
     {
      "id": "expr_list",
      "hits": 52,
      "depth": 5,
      "alts": 2
     }
    ],
    "edges": [
     [
      0,
      1
     ],
     [
      1,
      2
     ],
     [
      1,
      3
     ],
     [
      1,
      4
     ],
     [
      1,
      5
     ],
     [
      1,
      6
     ],
     [
      1,
      7
     ],
     [
      1,
      8
     ],
     [
      1,
      9
     ],
     [
      1,
      10
     ],
     [
      2,
      19
     ],
     [
      3,
      14
     ],
     [
      4,
      12
     ],
     [
      5,
      12
     ],
     [
      5,
      15
     ],
     [
      5,
      19
     ],
     [
      6,
      16
     ],
     [
      7,
      17
     ],
     [
      8,
      11
     ],
     [
      8,
      18
     ],
     [
      9,
      12
     ],
     [
      10,
      13
     ],
     [
      11,
      23
     ],
     [
      12,
      14
     ],
     [
      12,
      25
     ],
     [
      12,
      28
     ],
     [
      12,
      30
     ],
     [
      13,
      1
     ],
     [
      14,
      20
     ],
     [
      14,
      22
     ],
     [
      14,
      24
     ],
     [
      14,
      26
     ],
     [
      14,
      27
     ],
     [
      17,
      14
     ],
     [
      17,
      29
     ],
     [
      19,
      1
     ],
     [
      19,
      21
     ],
     [
      20,
      31
     ],
     [
      20,
      32
     ],
     [
      23,
      14
     ],
     [
      23,
      21
     ],
     [
      26,
      33
     ],
     [
      30,
      14
     ],
     [
      31,
      14
     ],
     [
      33,
      14
     ]
    ]
   },
   "export": "downloads/query_dsl.zip",
   "id": "query_dsl",
   "name": "QueryDSL",
   "seeds": 8,
   "seed_example": "SELECT p . product_id , p . name , SUM ( oi . quantity ) AS total_sold FROM products AS p LEFT JOIN order_items AS oi ON p . product_id = oi . product_id WHERE oi . created_at BETWEEN 1000 AND 9999 GROUP BY p . product_id , p . name HAVING SUM ( oi . quantity ) > 10 ORDER BY total_sold DESC LIMIT 50 ;",
   "grammar_lines": 61,
   "spec_rules": 5,
   "metrics": {
    "pairs": 574,
    "programs": 115,
    "train": 514,
    "val": 60,
    "skeletons": 190,
    "rejected": 75,
    "acceptance": 60.5,
    "coverage": 100.0,
    "coverage_k": 100.0,
    "min_hits": 3,
    "constructs": 119,
    "alt_coverage": 80.56,
    "precision": 100.0,
    "recall": 89.7,
    "jaccard": 0.2697,
    "shapes": 115,
    "seed_vocab": 97.7,
    "idiom": 100.0,
    "distinct3": 0.6779
   },
   "tasks": {
    "generate": 230,
    "explain": 115,
    "bugfix": 114,
    "complete": 115
   },
   "rejections": {
    "semantic": 65,
    "unrealistic_size": 10
   },
   "bug_kinds": {
    "value_out_of_range": 18,
    "keyword_typo": 38,
    "missing_token": 55,
    "duplicate_name": 3
   },
   "constructs": {
    "agg_arg": 180,
    "agg_arg -> '*'": 10,
    "agg_arg -> expr": 170,
    "agg_expr": 180,
    "agg_func": 180,
    "agg_func -> 'AVG'": 34,
    "agg_func -> 'COUNT'": 62,
    "agg_func -> 'MAX'": 16,
    "agg_func -> 'MIN'": 21,
    "agg_func -> 'SUM'": 47,
    "alias": 302,
    "arith_op": 40,
    "arith_op -> '*'": 10,
    "arith_op -> '+'": 14,
    "arith_op -> '-'": 7,
    "arith_op -> '/'": 9,
    "column_expr": 422,
    "column_expr -> '*'": 41,
    "column_expr -> alias": 136,
    "column_expr -> expr": 381,
    "column_list": 167,
    "column_list -> repeat(',' column_expr)": 123,
    "column_ref": 916,
    "column_ref -> '.'": 642,
    "compare_op": 157,
    "compare_op -> '!='": 19,
    "compare_op -> '<'": 9,
    "compare_op -> '<='": 3,
    "compare_op -> '<>'": 3,
    "compare_op -> '='": 78,
    "compare_op -> '>'": 30,
    "compare_op -> '>='": 15,
    "condition": 369,
    "condition -> '('": 57,
    "condition -> ')'": 57,
    "condition -> 'AND'": 22,
    "condition -> 'BETWEEN'": 22,
    "condition -> 'IN'": 29,
    "condition -> 'IS'": 63,
    "condition -> 'LIKE'": 13,
    "condition -> 'NOT'": 69,
    "condition -> 'NULL'": 63,
    "condition -> ESCAPED_STRING": 13,
    "condition -> compare_op": 157,
    "condition -> condition": 85,
    "condition -> expr": 284,
    "condition -> logical_op": 40,
    "condition -> value_list": 29,
    "cte_def": 47,
    "expr": 1531,
    "expr -> '('": 48,
    "expr -> ')'": 48,
    "expr -> agg_expr": 180,
    "expr -> arith_op": 40,
    "expr -> column_ref": 916,
    "expr -> expr": 88,
    "expr -> func_expr": 97,
    "expr -> literal": 250,
    "expr_list": 52,
    "expr_list -> repeat(',' expr)": 9,
    "from_clause": 167,
    "func_expr": 97,
    "func_expr -> expr_list": 52,
    "group_clause": 79,
    "group_clause -> repeat(',' expr)": 38,
    "having_clause": 78,
    "join_clause": 75,
    "join_type": 75,
    "join_type -> 'CROSS'": 5,
    "join_type -> 'FULL OUTER'": 9,
    "join_type -> 'INNER'": 37,
    "join_type -> 'LEFT'": 19,
    "join_type -> 'RIGHT'": 5,
    "limit_clause": 82,
    "limit_clause -> offset_clause": 8,
    "literal": 250,
    "literal -> 'FALSE'": 12,
    "literal -> 'NULL'": 16,
    "literal -> 'TRUE'": 25,
    "literal -> ESCAPED_STRING": 104,
    "literal -> FLOAT": 7,
    "literal -> INT": 86,
    "logical_op": 40,
    "logical_op -> 'AND'": 36,
    "logical_op -> 'OR'": 4,
    "offset_clause": 8,
    "order_clause": 89,
    "order_clause -> repeat(',' order_item)": 3,
    "order_dir": 87,
    "order_dir -> 'ASC'": 5,
    "order_dir -> 'DESC'": 82,
    "order_item": 92,
    "order_item -> order_dir": 87,
    "query": 167,
    "query -> group_clause": 79,
    "query -> having_clause": 78,
    "query -> limit_clause": 82,
    "query -> order_clause": 89,
    "query -> repeat(join_clause)": 74,
    "query -> where_clause": 91,
    "query -> with_clause": 44,
    "select_clause": 167,
    "select_clause -> select_modifier": 21,
    "select_modifier": 21,
    "select_modifier -> 'ALL'": 7,
    "select_modifier -> 'DISTINCT'": 14,
    "start": 115,
    "start -> ';'": 109,
    "table_ref": 242,
    "table_ref -> '('": 5,
    "table_ref -> ')'": 5,
    "table_ref -> NAME": 237,
    "table_ref -> alias": 166,
    "table_ref -> query": 5,
    "value_list": 29,
    "value_list -> repeat(',' expr)": 18,
    "where_clause": 91,
    "with_clause": 44,
    "with_clause -> repeat(',' cte_def)": 3
   },
   "samples": [
    {
     "task": "generate",
     "style": "beginner",
     "instruction": "As a QueryDSL beginner, how would I write a query that returns the columns `total_sold.score, FALSE, id.product_id, COUNT (*) AS sensors, MONTH (timestamp_products (), oi.sensor_id), AVG (tier), SUM (order_count) AS peak_value, COUNT (month) AS region_timestamp` from `active_users`?",
     "response": "SELECT total_sold . score , FALSE , id . product_id , COUNT ( * ) AS sensors , MONTH ( timestamp_products ( ) , oi . sensor_id ) , AVG ( tier ) , SUM ( order_count ) AS peak_value , COUNT ( month ) AS region_timestamp FROM active_users ORDER BY c DESC ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 9
    },
    {
     "task": "generate",
     "style": "beginner",
     "instruction": "As a QueryDSL beginner, how would I write a query that returns the columns `order_count` from `order_items`, keeping only rows where `t.created_at + customer_count != amount.region_id`, keeping groups where `a.transaction_id = total_sold.peak_value`, sorted by `(user_id.transaction_id) DESC`, returning at most 7505 rows?",
     "response": "SELECT order_count FROM order_items WHERE t . created_at + customer_count != amount . region_id HAVING a . transaction_id = total_sold . peak_value ORDER BY ( user_id . transaction_id ) DESC LIMIT 7505",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 6
    },
    {
     "task": "generate",
     "style": "terse",
     "instruction": "In QueryDSL, write a query that returns the columns `(s.sensor_id) AS r` from `monthly_revenue` aliased as `o`, full outer joined with `monthly_revenue` aliased as `o` on `month.region_id IN (9999) AND NOT SUM (avg_score.quantity) > user_id`, grouped by `timestamp, \"update\" + name.region_id`.",
     "response": "SELECT COUNT ( s . sensor_id ) AS r FROM monthly_revenue AS o FULL OUTER JOIN monthly_revenue AS o ON month . region_id IN ( 9999 ) AND NOT SUM ( avg_score . quantity ) > user_id GROUP BY timestamp , \"update\" + name . region_id ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 10
    },
    {
     "task": "generate",
     "style": "beginner",
     "instruction": "As a QueryDSL beginner, how would I write a query that returns the columns `(o) AS r, *, *, t.id, revenue, oi.region_id, AVG (peak_value) AS c, SUM (customer_count) AS action_transactions, 100 AS customer_count, o.tier AS audit_created` from `location`?",
     "response": "SELECT MIN ( o ) AS r , * , * , t . id , revenue , oi . region_id , AVG ( peak_value ) AS c , SUM ( customer_count ) AS action_transactions , 100 AS customer_count , o . tier AS audit_created FROM location GROUP BY e_a . region , peak_value . tier ORDER BY sensors . score_customers ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 0.842,
     "bug_kind": null,
     "error": null,
     "ast_depth": 9
    },
    {
     "task": "explain",
     "style": "explain",
     "instruction": "Describe the behaviour of the following QueryDSL query.\n```\nSELECT ALL MAX ( status ) , MIN ( peak_value ) FROM users AS e GROUP BY \"create\" HAVING created_active . score BETWEEN \"create\" AND t . active ;\n```",
     "response": "This QueryDSL code is a query that returns the all columns `(status), MIN (peak_value)` from `users` aliased as `e`, grouped by `\"create\"`, keeping groups where `created_active.score BETWEEN \"create\" AND t.active`.\n\nStep by step:\n- The all columns `(status), MIN (peak_value)`\n- `users` aliased as `e`",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 9
    },
    {
     "task": "explain",
     "style": "explain",
     "instruction": "Explain what this QueryDSL code does:\n```\nSELECT avg_score . sold_transactions AS r , ( 1000 ) , peak_value . region , MIN ( name_month ) , ( p . id ) FROM transactions AS oi ;\n```",
     "response": "This QueryDSL code is a query that returns the columns `avg_score.sold_transactions AS r, (1000), peak_value.region, MIN (name_month), (p.id)` from `transactions` aliased as `oi`.\n\nStep by step:\n- The columns `avg_score.sold_transactions AS r, (1000), peak_value.region, MIN (name_month), (p.id)`\n- `transactions` aliased as `oi`",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 9
    },
    {
     "task": "bugfix",
     "style": "keyword_typo",
     "instruction": "This QueryDSL query is rejected with the error \"No terminal matches 'L' in the current parser context, at line 1 col 153\". Fix it and return the corrected code.\n```\nSELECT product_quantity AS o , avg_score AS s , SUM ( oi ) FROM count_status AS t GROUP BY user_id . quantity , a . quantity HAVING \"create\" > readings LIMI 12 OFFSET 25 ;\n```",
     "response": "SELECT product_quantity AS o , avg_score AS s , SUM ( oi ) FROM count_status AS t GROUP BY user_id . quantity , a . quantity HAVING \"create\" > readings LIMIT 12 OFFSET 25 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "keyword_typo",
     "error": "No terminal matches 'L' in the current parser context, at line 1 col 153",
     "ast_depth": 9
    },
    {
     "task": "bugfix",
     "style": "missing_token",
     "instruction": "This QueryDSL query is rejected with the error \"No terminal matches '9' in the current parser context, at line 1 col 150\". Fix it and return the corrected code.\n```\nSELECT SUM ( readings . timestamp ) FROM orders LEFT JOIN audit_e AS o ON avg_score . location = month . active_users HAVING customer_count . active 9999 * avg_score LIMIT 4238 ;\n```",
     "response": "SELECT SUM ( readings . timestamp ) FROM orders LEFT JOIN audit_e AS o ON avg_score . location = month . active_users HAVING customer_count . active = 9999 * avg_score LIMIT 4238 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "missing_token",
     "error": "No terminal matches '9' in the current parser context, at line 1 col 150",
     "ast_depth": 9
    },
    {
     "task": "bugfix",
     "style": "keyword_typo",
     "instruction": "This QueryDSL query is rejected with the error \"No terminal matches 'H' in the current parser context, at line 1 col 41\". Fix it and return the corrected code.\n```\nSELECT DISTINCT month FROM transactions HWERE 25 < 100 GROUP BY audit_log ( 21.06 , MONTH ( a . value ) ) , revenue . active HAVING \"delete\" >= p ORDER BY p . product_id DESC LIMIT 3508 ;\n```",
     "response": "SELECT DISTINCT month FROM transactions WHERE 25 < 100 GROUP BY audit_log ( 21.06 , MONTH ( a . value ) ) , revenue . active HAVING \"delete\" >= p ORDER BY p . product_id DESC LIMIT 3508 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "keyword_typo",
     "error": "No terminal matches 'H' in the current parser context, at line 1 col 41",
     "ast_depth": 10
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following QueryDSL query so that it is a query that returns the columns `oi.name AS revenue, avg_score.transaction_id AS o` from `id_e` aliased as `p`, grouped by `monthly_items.total_sensors, MONTH (oi_value.location * orders.value)`, returning at most 500 rows.\n```\nSELECT oi . name AS revenue , avg_score . transaction_id AS o FROM id_e AS\n```",
     "response": "SELECT oi . name AS revenue , avg_score . transaction_id AS o FROM id_e AS p GROUP BY monthly_items . total_sensors , MONTH ( oi_value . location * orders . value ) LIMIT 500 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 8
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following QueryDSL query so that it is a query that returns the columns `log_audit, o.id AS users_location` from `readings_avg` aliased as `o`, inner joined with `users` aliased as `sensor_id` on `a.value = oi`, grouped by `s`.\n```\nSELECT log_audit , o . id AS users_location FROM readings_avg AS o INNER JOIN users AS sensor_id ON\n```",
     "response": "SELECT log_audit , o . id AS users_location FROM readings_avg AS o INNER JOIN users AS sensor_id ON a . value = oi GROUP BY s ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": null,
     "error": null,
     "ast_depth": 6
    }
   ]
  }
 ],
 "ollama": {
  "programs": 5,
  "pairs": 30,
  "precision": 100.0,
  "rejections": {
   "syntax": 25,
   "semantic": 5,
   "structural_duplicate": 2
  },
  "eval": {
   "prompt_a_syntax_pct": 0.0,
   "prompt_a_semantic_pct": 0.0,
   "prompt_b_syntax_pct": 0.0,
   "prompt_b_semantic_pct": 0.0,
   "n_eval": 3,
   "is_simulated": false,
   "note": ""
  }
 }
};
