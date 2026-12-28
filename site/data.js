window.GF_DATA = {
 "languages": [
  {
   "graph": {
    "nodes": [
     {
      "id": "start",
      "hits": 96,
      "depth": 0,
      "alts": 1
     },
     {
      "id": "cobol_program",
      "hits": 96,
      "depth": 1,
      "alts": 2
     },
     {
      "id": "data_div",
      "hits": 95,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "identification_div",
      "hits": 96,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "procedure_div",
      "hits": 96,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "data_item",
      "hits": 197,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "statement",
      "hits": 308,
      "depth": 3,
      "alts": 7
     },
     {
      "id": "add_stmt",
      "hits": 29,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "compute_stmt",
      "hits": 41,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "display_stmt",
      "hits": 86,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "if_stmt",
      "hits": 26,
      "depth": 4,
      "alts": 8
     },
     {
      "id": "level",
      "hits": 197,
      "depth": 4,
      "alts": 3
     },
     {
      "id": "literal",
      "hits": 182,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "move_stmt",
      "hits": 40,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "perform_stmt",
      "hits": 43,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "pic_clause",
      "hits": 197,
      "depth": 4,
      "alts": 5
     },
     {
      "id": "subtract_stmt",
      "hits": 43,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "arith_op",
      "hits": 28,
      "depth": 5,
      "alts": 4
     },
     {
      "id": "condition",
      "hits": 26,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "display_arg",
      "hits": 111,
      "depth": 5,
      "alts": 2
     },
     {
      "id": "expr",
      "hits": 233,
      "depth": 5,
      "alts": 3
     },
     {
      "id": "compare_op",
      "hits": 26,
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
    "pairs": 480,
    "programs": 96,
    "train": 430,
    "val": 50,
    "skeletons": 140,
    "rejected": 44,
    "acceptance": 68.6,
    "coverage": 100.0,
    "coverage_k": 98.46,
    "min_hits": 3,
    "constructs": 65,
    "alt_coverage": 100.0,
    "precision": 100.0,
    "recall": 95.4,
    "jaccard": 0.408,
    "shapes": 96,
    "seed_vocab": 87.5,
    "idiom": 100.0,
    "distinct3": 0.3818
   },
   "tasks": {
    "generate": 192,
    "explain": 96,
    "bugfix": 96,
    "complete": 96
   },
   "rejections": {
    "unrealistic_size": 6,
    "semantic": 30,
    "structural_duplicate": 8
   },
   "bug_kinds": {
    "missing_token": 24,
    "keyword_typo": 21,
    "undeclared_reference": 18,
    "value_out_of_range": 21,
    "duplicate_name": 12
   },
   "constructs": {
    "add_stmt": 29,
    "arith_op": 28,
    "arith_op -> '*'": 15,
    "arith_op -> '+'": 3,
    "arith_op -> '-'": 4,
    "arith_op -> '/'": 6,
    "cobol_program": 96,
    "cobol_program -> data_div": 95,
    "compare_op": 26,
    "compare_op -> '<'": 4,
    "compare_op -> '<='": 1,
    "compare_op -> '='": 7,
    "compare_op -> '>'": 10,
    "compare_op -> '>='": 4,
    "compute_stmt": 41,
    "compute_stmt -> arith_op": 28,
    "condition": 26,
    "data_div": 95,
    "data_item": 197,
    "data_item -> 'VALUE'": 182,
    "data_item -> literal": 182,
    "display_arg": 111,
    "display_arg -> NAME": 59,
    "display_arg -> STRING": 52,
    "display_stmt": 86,
    "expr": 233,
    "expr -> INT": 81,
    "expr -> NAME": 131,
    "expr -> STRING": 21,
    "identification_div": 96,
    "if_stmt": 26,
    "if_stmt -> 'ELSE'": 9,
    "if_stmt -> 'END-IF'": 11,
    "if_stmt -> 'END-IF.'": 15,
    "if_stmt -> 'THEN'": 12,
    "level": 197,
    "level -> '01'": 141,
    "level -> '05'": 46,
    "level -> '77'": 10,
    "literal": 182,
    "literal -> INT": 166,
    "literal -> STRING": 16,
    "move_stmt": 40,
    "perform_stmt": 43,
    "perform_stmt -> 'END-PERFORM'": 12,
    "perform_stmt -> 'END-PERFORM.'": 31,
    "pic_clause": 197,
    "pic_clause -> ')'": 136,
    "pic_clause -> ')V99'": 40,
    "pic_clause -> '9'": 18,
    "pic_clause -> '9('": 160,
    "pic_clause -> 'X'": 3,
    "pic_clause -> 'X('": 16,
    "pic_clause -> INT": 176,
    "procedure_div": 96,
    "start": 96,
    "statement": 308,
    "statement -> add_stmt": 29,
    "statement -> compute_stmt": 41,
    "statement -> display_stmt": 86,
    "statement -> if_stmt": 26,
    "statement -> move_stmt": 40,
    "statement -> perform_stmt": 43,
    "statement -> subtract_stmt": 43,
    "subtract_stmt": 43
   },
   "samples": [
    {
     "task": "generate",
     "style": "terse",
     "instruction": "Write a COBOL program with PROGRAM-ID `CALC-PAY` that declares `DISCOUNT` (PIC `9(16)V99`, initial value 250), `HOURS-WORKED` (PIC `9(6)`, initial value 25) and `CUST-NAME` (PIC `9(13)`, initial value 500), and whose procedure computes `CUST-NAME = DISCOUNT * DISCOUNT`.",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. CALC-PAY .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 DISCOUNT PIC 9(16)V99 VALUE 250 .\n05 HOURS-WORKED PIC 9(6) VALUE 25 .\n01 CUST-NAME PIC 9(13) VALUE 500 .\nPROCEDURE DIVISION.\nCOMPUTE CUST-NAME = DISCOUNT * DISCOUNT .\nSTOP RUN.",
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
     "style": "terse",
     "instruction": "In COBOL, write a program with PROGRAM-ID `HELLO-WORLD` that declares `REC-WORKED` (PIC `9(9)`, initial value 25), `COUNTER` (PIC `9(6)`, initial value 500) and `BALANCE-HOURS` (PIC `9(17)V99`, initial value 20), and whose procedure displays `\"STANDARD PRICE\"`.",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. HELLO-WORLD .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n77 REC-WORKED PIC 9(9) VALUE 25 .\n05 COUNTER PIC 9(6) VALUE 500 .\n01 BALANCE-HOURS PIC 9(17)V99 VALUE 20 .\nPROCEDURE DIVISION.\nDISPLAY \"STANDARD PRICE\" .\nSTOP RUN.",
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
     "style": "terse",
     "instruction": "Create a COBOL program with PROGRAM-ID `CALC-PAY` that declares `COUNTER` (PIC `9(14)`, initial value 20), `DISCOUNT` (PIC `9(3)V99`, initial value 0) and `HOURS-WORKED` (PIC `9(6)`, initial value 25), and whose procedure displays `\"ALICE\"` and `\"STANDARD PRICE\"`.",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. CALC-PAY .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 COUNTER PIC 9(14) VALUE 20 .\n05 DISCOUNT PIC 9(3)V99 VALUE 0 .\n01 HOURS-WORKED PIC 9(6) VALUE 25 .\nPROCEDURE DIVISION.\nDISPLAY \"ALICE\" \"STANDARD PRICE\" .\nSTOP RUN.",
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
     "style": "beginner",
     "instruction": "As a COBOL beginner, how would I write a program with PROGRAM-ID `CUST-NAME` that declares `COUNTER` (PIC `9(7)V99`, initial value 0), `DISCOUNT` (PIC `9(5)V99`, initial value 40), `BALANCE` (PIC `X(14)`) and `ORDER-CHECK` (PIC `9(3)`), and whose procedure displays `ORDER-CHECK`?",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. CUST-NAME .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 COUNTER PIC 9(7)V99 VALUE 0 .\n05 DISCOUNT PIC 9(5)V99 VALUE 40 .\n01 BALANCE PIC X(14) .\n01 ORDER-CHECK PIC 9(3) .\nPROCEDURE DIVISION.\nDISPLAY ORDER-CHECK .\nSTOP RUN.",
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
     "instruction": "Explain what this COBOL code does:\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. HELLO-WORLD .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 BALANCE PIC 9(7) VALUE 30 .\nPROCEDURE DIVISION.\nADD 750 TO BALANCE .\nMOVE 750 TO BALANCE .\nSTOP RUN.\n```",
     "response": "This COBOL code is a program with PROGRAM-ID `HELLO-WORLD` that declares `BALANCE` (PIC `9(7)`, initial value 30), and whose procedure adds `750` to `BALANCE`; moves `750` into `BALANCE`.\n\nStep by step:\n- `BALANCE` (PIC `9(7)`, initial value 30)\n- Adds `750` to `BALANCE`\n- Moves `750` into `BALANCE`",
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
     "instruction": "Explain what this COBOL code does:\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. CALC-PAY .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 BALANCE PIC 9(2)V99 VALUE 250 .\nPROCEDURE DIVISION.\nCOMPUTE BALANCE = BALANCE * BALANCE .\nSTOP RUN.\n```",
     "response": "This COBOL code is a program with PROGRAM-ID `CALC-PAY` that declares `BALANCE` (PIC `9(2)V99`, initial value 250), and whose procedure computes `BALANCE = BALANCE * BALANCE`.\n\nStep by step:\n- `BALANCE` (PIC `9(2)V99`, initial value 250)\n- Computes `BALANCE = BALANCE * BALANCE`",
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
     "instruction": "This COBOL program is rejected with the error \"[value_range] pic_clause value 66.0 out of range [1, 30]\". Fix it and return the corrected code.\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. CALC-PAY .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 PAY-RATE PIC 9(66) VALUE 500 .\nPROCEDURE DIVISION.\nCOMPUTE PAY-RATE = PAY-RATE .\nSTOP RUN.\n```",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. CALC-PAY .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 PAY-RATE PIC 9(3) VALUE 500 .\nPROCEDURE DIVISION.\nCOMPUTE PAY-RATE = PAY-RATE .\nSTOP RUN.",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 0.75,
     "bug_kind": "value_out_of_range",
     "error": "[value_range] pic_clause value 66.0 out of range [1, 30]",
     "ast_depth": 5
    },
    {
     "task": "bugfix",
     "style": "value_out_of_range",
     "instruction": "This COBOL program is rejected with the error \"[value_range] pic_clause value 34.0 out of range [1, 30]\". Fix it and return the corrected code.\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. BALANCE .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n05 DISCOUNT PIC 9(34) VALUE 500 .\nPROCEDURE DIVISION.\nCOMPUTE DISCOUNT = DISCOUNT + 500 .\nSTOP RUN.\n```",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. BALANCE .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n05 DISCOUNT PIC 9(3) VALUE 500 .\nPROCEDURE DIVISION.\nCOMPUTE DISCOUNT = DISCOUNT + 500 .\nSTOP RUN.",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "value_out_of_range",
     "error": "[value_range] pic_clause value 34.0 out of range [1, 30]",
     "ast_depth": 5
    },
    {
     "task": "bugfix",
     "style": "missing_token",
     "instruction": "Find and fix the bug in this COBOL program. Return the corrected code.\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. LOOP-COUNTER .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 GROSS-CUSTOMER PIC 9 VALUE 20 .\nPROCEDURE DIVISION.\nDISPLAY \"DISCOUNT APPLIED\" \"STANDARD PRICE\" MOVE 100 TO GROSS-CUSTOMER .\nSTOP RUN.\n```",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. LOOP-COUNTER .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 GROSS-CUSTOMER PIC 9 VALUE 20 .\nPROCEDURE DIVISION.\nDISPLAY \"DISCOUNT APPLIED\" \"STANDARD PRICE\" .\nMOVE 100 TO GROSS-CUSTOMER .\nSTOP RUN.",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "missing_token",
     "error": "No terminal matches '1' in the current parser context, at line 7 col 50",
     "ast_depth": 5
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following COBOL program so that it is a program with PROGRAM-ID `HELLO-WORLD` that declares `GROSS-PAY` (PIC `9(10)`, initial value 500), and whose procedure repeats 84 times: moves `25` into `GROSS-PAY`.\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. HELLO-WORLD .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n```",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. HELLO-WORLD .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n01 GROSS-PAY PIC 9(10) VALUE 500 .\nPROCEDURE DIVISION.\nPERFORM 84 TIMES\nMOVE 25 TO GROSS-PAY .\nEND-PERFORM.\nSTOP RUN.",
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
     "instruction": "Complete the following COBOL program so that it is a program with PROGRAM-ID `CUSTOMER-REC` that declares `DISCOUNT` (PIC `9(10)V99`, initial value 25) and `CUST-NAME` (PIC `9(3)V99`, initial value 5), and whose procedure adds `DISCOUNT` to `DISCOUNT`.\n```\nIDENTIFICATION DIVISION.\nPROGRAM-ID. CUSTOMER-REC .\nDATA DIVISION.\n```",
     "response": "IDENTIFICATION DIVISION.\nPROGRAM-ID. CUSTOMER-REC .\nDATA DIVISION.\nWORKING-STORAGE SECTION.\n05 DISCOUNT PIC 9(10)V99 VALUE 25 .\n01 CUST-NAME PIC 9(3)V99 VALUE 5 .\nPROCEDURE DIVISION.\nADD DISCOUNT TO DISCOUNT .\nSTOP RUN.",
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
      "hits": 126,
      "depth": 0,
      "alts": 1
     },
     {
      "id": "sql_stmt",
      "hits": 126,
      "depth": 1,
      "alts": 4
     },
     {
      "id": "delete_stmt",
      "hits": 4,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "insert_stmt",
      "hits": 21,
      "depth": 2,
      "alts": 4
     },
     {
      "id": "select_stmt",
      "hits": 78,
      "depth": 2,
      "alts": 32
     },
     {
      "id": "update_stmt",
      "hits": 23,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "group_clause",
      "hits": 32,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "join_clause",
      "hits": 43,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "limit_clause",
      "hits": 31,
      "depth": 3,
      "alts": 1
     },
     {
      "id": "order_clause",
      "hits": 41,
      "depth": 3,
      "alts": 3
     },
     {
      "id": "select_list",
      "hits": 78,
      "depth": 3,
      "alts": 3
     },
     {
      "id": "value",
      "hits": 134,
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
      "hits": 263,
      "depth": 4,
      "alts": 5
     },
     {
      "id": "condition",
      "hits": 61,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "agg_fn",
      "hits": 70,
      "depth": 5,
      "alts": 5
     },
     {
      "id": "comp_op",
      "hits": 61,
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
    "pairs": 618,
    "programs": 126,
    "train": 554,
    "val": 64,
    "skeletons": 140,
    "rejected": 14,
    "acceptance": 90.0,
    "coverage": 100.0,
    "coverage_k": 100.0,
    "min_hits": 3,
    "constructs": 59,
    "alt_coverage": 94.87,
    "precision": 100.0,
    "recall": 84.6,
    "jaccard": 0.2039,
    "shapes": 126,
    "seed_vocab": 98.5,
    "idiom": 100.0,
    "distinct3": 0.5128
   },
   "tasks": {
    "generate": 252,
    "explain": 126,
    "bugfix": 126,
    "complete": 114
   },
   "rejections": {
    "structural_duplicate": 13,
    "unrealistic_size": 1
   },
   "bug_kinds": {
    "missing_token": 56,
    "keyword_typo": 58,
    "value_out_of_range": 12
   },
   "constructs": {
    "agg_fn": 70,
    "agg_fn -> 'AVG'": 19,
    "agg_fn -> 'COUNT'": 33,
    "agg_fn -> 'MAX'": 7,
    "agg_fn -> 'MIN'": 3,
    "agg_fn -> 'SUM'": 8,
    "col_item": 263,
    "col_item -> '('": 70,
    "col_item -> ')'": 70,
    "col_item -> '*'": 23,
    "col_item -> 'AS'": 55,
    "col_item -> NAME": 258,
    "col_item -> agg_fn": 70,
    "comp_op": 61,
    "comp_op -> '!='": 10,
    "comp_op -> '<'": 6,
    "comp_op -> '<='": 3,
    "comp_op -> '='": 10,
    "comp_op -> '>'": 8,
    "comp_op -> '>='": 24,
    "condition": 61,
    "delete_stmt": 4,
    "delete_stmt -> where_clause": 4,
    "group_clause": 32,
    "group_clause -> repeat(',' NAME)": 9,
    "insert_stmt": 21,
    "insert_stmt -> repeat(',' NAME)": 12,
    "insert_stmt -> repeat(',' value)": 15,
    "join_clause": 43,
    "join_clause -> 'INNER'": 32,
    "join_clause -> 'LEFT'": 11,
    "limit_clause": 31,
    "order_clause": 41,
    "order_clause -> 'ASC'": 20,
    "order_clause -> 'DESC'": 18,
    "select_list": 78,
    "select_list -> '*'": 8,
    "select_list -> col_item": 70,
    "select_list -> repeat(',' col_item)": 64,
    "select_stmt": 78,
    "select_stmt -> group_clause": 32,
    "select_stmt -> join_clause": 43,
    "select_stmt -> limit_clause": 31,
    "select_stmt -> order_clause": 41,
    "select_stmt -> where_clause": 28,
    "sql_stmt": 126,
    "sql_stmt -> delete_stmt": 4,
    "sql_stmt -> insert_stmt": 21,
    "sql_stmt -> select_stmt": 78,
    "sql_stmt -> update_stmt": 23,
    "start": 126,
    "update_stmt": 23,
    "update_stmt -> where_clause": 20,
    "value": 134,
    "value -> INT": 61,
    "value -> NAME": 22,
    "value -> STRING": 51,
    "where_clause": 52,
    "where_clause -> repeat('AND' 'OR' condition)": 9
   },
   "samples": [
    {
     "task": "generate",
     "style": "beginner",
     "instruction": "I'm new to SQL. Could you show me how to write a query that selects `customers.name, name, name, id, id, avg_audit, user_status, orders.amount, MAX (customers.name) AS total_audit, email` from the table `users`?",
     "response": "SELECT customers.name , name , name , id , id , avg_audit , user_status , orders.amount , MAX ( customers.name ) AS total_audit , email FROM users INNER JOIN customers.id ON customers.id = customers.id GROUP BY department_name ORDER BY name ASC LIMIT 50 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 0.75,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "generate",
     "style": "expert",
     "instruction": "SQL: implement a query that selects `failed_accounts, MAX (total_emp) AS salary_orders, email, orders.id, COUNT (*) AS employees` from the table `failed_attempts`, inner joined with `audit_sal` on `orders.customer_id = customers.id`, sorted by `customers.id DESC`. Return only the code.",
     "response": "SELECT failed_accounts , MAX ( total_emp ) AS salary_orders , email , orders.id , COUNT ( * ) AS employees FROM failed_attempts INNER JOIN audit_sal ON orders.customer_id = customers.id ORDER BY customers.id DESC ;",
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
     "style": "beginner",
     "instruction": "As a SQL beginner, how would I write a query that selects `name, attempts_salary, orders.amount, orders.amount, SUM (department) AS avg_sal, department, COUNT (*) AS orders.amount, customers.name, sal_avg, COUNT (*) AS email` from the table `employees`?",
     "response": "SELECT name , attempts_salary , orders.amount , orders.amount , SUM ( department ) AS avg_sal , department , COUNT ( * ) AS orders.amount , customers.name , sal_avg , COUNT ( * ) AS email FROM employees LEFT JOIN avg_name ON orders.customer_id = customers.id WHERE user_audit != 42 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 0.643,
     "bug_kind": null,
     "error": null,
     "ast_depth": 5
    },
    {
     "task": "generate",
     "style": "detailed",
     "instruction": "Write a SQL statement that meets the following requirements:\n- Query that selects `id_user, salary, emp_salary, email, user_avg, orders.amount, total_emp, COUNT (*) AS customers.name, customers_action, customers.name` from the table `action_emp`, grouped by `employees`",
     "response": "SELECT id_user , salary , emp_salary , email , user_avg , orders.amount , total_emp , COUNT ( * ) AS customers.name , customers_action , customers.name FROM action_emp GROUP BY employees ;",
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
     "instruction": "Describe the behaviour of the following SQL statement.\n```\nSELECT SUM ( department ) , orders.amount FROM employees INNER JOIN customers ON total_logs = sal_avg WHERE orders.id > 5 LIMIT 473 ;\n```",
     "response": "This SQL code is a query that selects `(department), orders.amount` from the table `employees`, inner joined with `customers` on `total_logs = sal_avg`, keeping only rows where `orders.id > 5`, returning at most 473 rows.\n\nStep by step:\n- Inner joined with `customers` on `total_logs = sal_avg`\n- `5`",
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
     "instruction": "Describe the behaviour of the following SQL statement.\n```\nSELECT failed_accounts , MAX ( total_emp ) AS salary_orders , email , orders.id , COUNT ( * ) AS employees FROM failed_attempts INNER JOIN audit_sal ON orders.customer_id = customers.id ORDER BY customers.id DESC ;\n```",
     "response": "This SQL code is a query that selects `failed_accounts, MAX (total_emp) AS salary_orders, email, orders.id, COUNT (*) AS employees` from the table `failed_attempts`, inner joined with `audit_sal` on `orders.customer_id = customers.id`, sorted by `customers.id DESC`.",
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
     "style": "keyword_typo",
     "instruction": "This SQL statement is rejected with the error \"No terminal matches 'O' in the current parser context, at line 1 col 148\". Fix it and return the corrected code.\n```\nSELECT orders.id , COUNT ( * ) AS customers.name , customers.name , name , salary , orders.amount , accounts FROM total_emp GROUP BY orders.amount OREDR BY total_emp ASC ;\n```",
     "response": "SELECT orders.id , COUNT ( * ) AS customers.name , customers.name , name , salary , orders.amount , accounts FROM total_emp GROUP BY orders.amount ORDER BY total_emp ASC ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "keyword_typo",
     "error": "No terminal matches 'O' in the current parser context, at line 1 col 148",
     "ast_depth": 5
    },
    {
     "task": "bugfix",
     "style": "keyword_typo",
     "instruction": "This SQL statement is rejected with the error \"No terminal matches '(' in the current parser context, at line 1 col 26\". Fix it and return the corrected code.\n```\nSELECT COUNT ( * ) , USM ( department ) AS avg_sal , COUNT ( email ) AS avg_sal FROM failed_name LEFT JOIN customers ON customers.id = orders.customer_id ORDER BY total_emp DESC ;\n```",
     "response": "SELECT COUNT ( * ) , SUM ( department ) AS avg_sal , COUNT ( email ) AS avg_sal FROM failed_name LEFT JOIN customers ON customers.id = orders.customer_id ORDER BY total_emp DESC ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "keyword_typo",
     "error": "No terminal matches '(' in the current parser context, at line 1 col 26",
     "ast_depth": 5
    },
    {
     "task": "bugfix",
     "style": "missing_token",
     "instruction": "This SQL statement is rejected with the error \"No terminal matches 'A' in the current parser context, at line 1 col 18\". Fix it and return the corrected code.\n```\nSELECT COUNT ( * AS total_emp , total_emp , name , orders_attempts , AVG ( salary ) , customers.name , status_email , id FROM employees ORDER BY name ASC ;\n```",
     "response": "SELECT COUNT ( * ) AS total_emp , total_emp , name , orders_attempts , AVG ( salary ) , customers.name , status_email , id FROM employees ORDER BY name ASC ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "missing_token",
     "error": "No terminal matches 'A' in the current parser context, at line 1 col 18",
     "ast_depth": 5
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following SQL statement so that it is a query that selects `id, total_emp, customers.name` from the table `users`, left joined with `action` on `customers.id = salary`, grouped by `audit_logs, department, department, total_audit`, returning at most 50 rows.\n```\nSELECT id , total_emp , customers.name FROM users LEFT JOIN action ON customers.id\n```",
     "response": "SELECT id , total_emp , customers.name FROM users LEFT JOIN action ON customers.id = salary GROUP BY audit_logs , department , department , total_audit LIMIT 50 ;",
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
     "ast_depth": 4
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following SQL statement so that it is a query that selects `orders.id, COUNT (*) AS customers.name, customers.name, name, salary, orders.amount, accounts` from the table `total_emp`, grouped by `orders.amount`, sorted by `total_emp ASC`.\n```\nSELECT orders.id , COUNT ( * ) AS customers.name , customers.name , name ,\n```",
     "response": "SELECT orders.id , COUNT ( * ) AS customers.name , customers.name , name , salary , orders.amount , accounts FROM total_emp GROUP BY orders.amount ORDER BY total_emp ASC ;",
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
      "hits": 102,
      "depth": 0,
      "alts": 1
     },
     {
      "id": "workflow",
      "hits": 106,
      "depth": 1,
      "alts": 2
     },
     {
      "id": "workflow_body",
      "hits": 797,
      "depth": 2,
      "alts": 4
     },
     {
      "id": "notify_block",
      "hits": 115,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "step_block",
      "hits": 365,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "trigger_block",
      "hits": 86,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "var_decl",
      "hits": 231,
      "depth": 3,
      "alts": 1
     },
     {
      "id": "expr",
      "hits": 429,
      "depth": 4,
      "alts": 7
     },
     {
      "id": "notify_body",
      "hits": 230,
      "depth": 4,
      "alts": 5
     },
     {
      "id": "notify_channel",
      "hits": 115,
      "depth": 4,
      "alts": 4
     },
     {
      "id": "step_body",
      "hits": 617,
      "depth": 4,
      "alts": 6
     },
     {
      "id": "step_ref",
      "hits": 172,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "trigger_event",
      "hits": 86,
      "depth": 4,
      "alts": 3
     },
     {
      "id": "action_stmt",
      "hits": 257,
      "depth": 5,
      "alts": 2
     },
     {
      "id": "call_stmt",
      "hits": 55,
      "depth": 5,
      "alts": 2
     },
     {
      "id": "condition_stmt",
      "hits": 59,
      "depth": 5,
      "alts": 4
     },
     {
      "id": "func_call",
      "hits": 4,
      "depth": 5,
      "alts": 2
     },
     {
      "id": "log_stmt",
      "hits": 138,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "message_trigger",
      "hits": 26,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "retry_stmt",
      "hits": 102,
      "depth": 5,
      "alts": 2
     },
     {
      "id": "schedule_trigger",
      "hits": 42,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "var_assign",
      "hits": 6,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "var_ref",
      "hits": 87,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "webhook_trigger",
      "hits": 18,
      "depth": 5,
      "alts": 1
     },
     {
      "id": "arg_list",
      "hits": 92,
      "depth": 6,
      "alts": 2
     },
     {
      "id": "condition",
      "hits": 59,
      "depth": 6,
      "alts": 2
     },
     {
      "id": "else_clause",
      "hits": 16,
      "depth": 6,
      "alts": 2
     },
     {
      "id": "compare_op",
      "hits": 40,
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
    "pairs": 510,
    "programs": 102,
    "train": 455,
    "val": 55,
    "skeletons": 156,
    "rejected": 54,
    "acceptance": 65.4,
    "coverage": 100.0,
    "coverage_k": 92.21,
    "min_hits": 3,
    "constructs": 77,
    "alt_coverage": 98.57,
    "precision": 100.0,
    "recall": 98.7,
    "jaccard": 0.2611,
    "shapes": 102,
    "seed_vocab": 99.2,
    "idiom": 100.0,
    "distinct3": 0.3189
   },
   "tasks": {
    "generate": 204,
    "explain": 102,
    "bugfix": 102,
    "complete": 102
   },
   "rejections": {
    "unrealistic_size": 23,
    "semantic": 31
   },
   "bug_kinds": {
    "missing_token": 28,
    "keyword_typo": 21,
    "duplicate_name": 23,
    "value_out_of_range": 17,
    "undeclared_reference": 13
   },
   "constructs": {
    "action_stmt": 257,
    "action_stmt -> arg_list": 88,
    "arg_list": 92,
    "arg_list -> repeat(',' expr)": 1,
    "call_stmt": 55,
    "call_stmt -> arg_list": 1,
    "compare_op": 40,
    "compare_op -> '!='": 1,
    "compare_op -> '<'": 2,
    "compare_op -> '<='": 2,
    "compare_op -> '=='": 3,
    "compare_op -> '>'": 31,
    "compare_op -> '>='": 1,
    "condition": 59,
    "condition -> compare_op": 40,
    "condition_stmt": 59,
    "condition_stmt -> else_clause": 16,
    "condition_stmt -> repeat(step_body)": 43,
    "else_clause": 16,
    "else_clause -> repeat(step_body)": 5,
    "expr": 429,
    "expr -> 'false'": 26,
    "expr -> 'true'": 42,
    "expr -> ESCAPED_STRING": 130,
    "expr -> FLOAT": 35,
    "expr -> INT": 105,
    "expr -> func_call": 4,
    "expr -> var_ref": 87,
    "func_call": 4,
    "func_call -> arg_list": 3,
    "log_stmt": 138,
    "message_trigger": 26,
    "notify_block": 115,
    "notify_block -> repeat(notify_body)": 102,
    "notify_body": 230,
    "notify_body -> 'message'": 45,
    "notify_body -> 'on_failure'": 39,
    "notify_body -> 'on_success'": 54,
    "notify_body -> 'subject'": 35,
    "notify_body -> 'to'": 57,
    "notify_body -> ESCAPED_STRING": 137,
    "notify_channel": 115,
    "notify_channel -> 'email'": 30,
    "notify_channel -> 'pagerduty'": 24,
    "notify_channel -> 'slack'": 48,
    "notify_channel -> 'webhook'": 13,
    "retry_stmt": 102,
    "retry_stmt -> repeat(step_body)": 48,
    "schedule_trigger": 42,
    "start": 102,
    "step_block": 365,
    "step_block -> repeat(step_body)": 254,
    "step_body": 617,
    "step_body -> action_stmt": 257,
    "step_body -> call_stmt": 55,
    "step_body -> condition_stmt": 59,
    "step_body -> log_stmt": 138,
    "step_body -> retry_stmt": 102,
    "step_body -> var_assign": 6,
    "step_ref": 172,
    "trigger_block": 86,
    "trigger_block -> repeat(step_ref)": 77,
    "trigger_event": 86,
    "trigger_event -> message_trigger": 26,
    "trigger_event -> schedule_trigger": 42,
    "trigger_event -> webhook_trigger": 18,
    "var_assign": 6,
    "var_decl": 231,
    "var_ref": 87,
    "webhook_trigger": 18,
    "workflow": 106,
    "workflow -> repeat(workflow_body)": 106,
    "workflow_body": 797,
    "workflow_body -> notify_block": 115,
    "workflow_body -> step_block": 365,
    "workflow_body -> trigger_block": 86,
    "workflow_body -> var_decl": 231
   },
   "samples": [
    {
     "task": "generate",
     "style": "detailed",
     "instruction": "Implement a WorkflowDSL workflow. Requirements:\n- Declares the variable `null_threshold` = `\"customer_events\"`\n- Defines the step `validate_payment`, which retries up to 7 times: calls the action `notify_team`\n- Defines the step `triage`, which retries up to 2 times: logs \"Triage complete\"; retries up to 1 times: retries up to 1 times; calls the action `process_logs`; checks whether `null_threshold != 500` and if so calls the action `write_output`",
     "response": "workflow user_onboarding {\n  var null_threshold = \"customer_events\" ;\n  step validate_payment {\n    retry 7 times {\n      action notify_team ( ) ;\n    }\n  }\n  step triage {\n    retry 2 times {\n      log \"Triage complete\" ;\n    }\n    retry 1 times {\n      retry 1 times {\n      }\n    }\n    action process_logs ( ) ;\n    if ( null_threshold != 500 ) {\n      action write_output ( ) ;\n    }\n  }\n}",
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
     "ast_depth": 8
    },
    {
     "task": "generate",
     "style": "terse",
     "instruction": "In WorkflowDSL, write a workflow named `daily_etl` that sends a notification via email (`message` \"data-team@company.com\" and `message` \"prod-logs-2026\"); declares the variable `threshold` = `0`; defines the step `send_welcome`, which calls the action `write_output`; retries up to 7 times: retries up to 7 times; declares the variable `source_api` = `100`; sends a notification via email; sends a notification via pagerduty (`on_failure`).",
     "response": "workflow daily_etl {\n  notify email {\n    message \"data-team@company.com\" ;\n    message \"prod-logs-2026\" ;\n  }\n  var threshold = 0 ;\n  step send_welcome {\n    action write_output ( ) ;\n    retry 7 times {\n      retry 7 times {\n      }\n    }\n  }\n  var source_api = 100 ;\n  notify email {\n  }\n  notify pagerduty {\n    on_failure ;\n  }\n}",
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
     "instruction": "Write a WorkflowDSL workflow named `payment_processor` that is triggered by messages on \"alert.fired\" and then runs the steps `validate_payment` and `archive_logs`; declares the variable `table_name` = `\"Data fetched\"`; declares the variable `threshold` = `7`; defines the step `validate_payment`, which calls the action `filter_rows` with `true`; defines the step `archive_logs`, which retries up to 10 times: calls the action `compute_hash`.",
     "response": "workflow payment_processor {\n  on message ( \"alert.fired\" ) {\n    run validate_payment ;\n    run archive_logs ;\n  }\n  var table_name = \"Data fetched\" ;\n  var threshold = 7 ;\n  step validate_payment {\n    action filter_rows ( true ) ;\n  }\n  step archive_logs {\n    retry 10 times {\n      action compute_hash ( ) ;\n    }\n  }\n}",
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
     "style": "expert",
     "instruction": "WorkflowDSL: implement a workflow named `payment_processor` that defines the step `model_name`, which logs \"payment.initiated\"; retries up to 6 times; calls the action `cache_result`; calls the action `emit_event`; is triggered by the schedule \"Retries exhausted\" and then runs the steps `model_name` and `model_name`; declares the variable `notify_team` = `\"fraud_detector_v2\"`; sends a notification via slack (`to` \"#onboarding-alerts\" and `to` \"#ml-ops\"). Return only the code.",
     "response": "workflow payment_processor {\n  step model_name {\n    log \"payment.initiated\" ;\n    retry 6 times {\n    }\n    action cache_result ( ) ;\n    action emit_event ( ) ;\n  }\n  on schedule ( \"Retries exhausted\" ) {\n    run model_name ;\n    run model_name ;\n  }\n  var notify_team = \"fraud_detector_v2\" ;\n  notify slack {\n    to \"#onboarding-alerts\" ;\n    to \"#ml-ops\" ;\n  }\n}",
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
     "instruction": "Describe the behaviour of the following WorkflowDSL workflow.\n```\nworkflow payment_processor {\n  step model_name {\n    log \"payment.initiated\" ;\n    retry 6 times {\n    }\n    action cache_result ( ) ;\n    action emit_event ( ) ;\n  }\n  on schedule ( \"Retries exhausted\" ) {\n    run model_name ;\n    run model_name ;\n  }\n  var notify_team = \"fraud_detector_v2\" ;\n  notify slack {\n    to \"#onboarding-alerts\" ;\n    to \"#ml-ops\" ;\n  }\n}\n```",
     "response": "This WorkflowDSL code is a workflow named `payment_processor` that defines the step `model_name`, which logs \"payment.initiated\"; retries up to 6 times; calls the action `cache_result`; calls the action `emit_event`; is triggered by the schedule \"Retries exhausted\" and then runs the steps `model_name` and `model_name`; declares the variable `notify_team` = `\"fraud_detector_v2\"`; sends a notification via slack (`to` \"#onboarding-alerts\" and `to` \"#ml-ops\").\n\nStep by step:\n- Defines the step `model_name`, which logs \"payment.initiated\"; retries up to 6 times; calls the action `cache_result`; calls the action `emit_event`\n- Is triggered by the schedule \"Retries exhausted\" and then runs the steps `model_name` and `model_name`\n- Declares the variable `notify_team` = `\"fraud_detector_v2\"`\n- Sends a notification via slack (`to` \"#onboarding-alerts\" and `to` \"#ml-ops\")",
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
     "instruction": "Explain what this WorkflowDSL code does:\n```\nworkflow incident_responder {\n  var log_bucket = \"orders\" ;\n  on schedule ( \"*/15 * * * *\" ) {\n    run aggregate_counts ;\n    run aggregate_counts ;\n  }\n  step aggregate_counts {\n    log \"New user onboarded successfully\" ;\n    action write_output ( log_bucket ) ;\n    if ( log_bucket > log_bucket ) {\n      action upsert_dest ( ) ;\n    }\n    else {\n    }\n  }\n}\n```",
     "response": "This WorkflowDSL code is a workflow named `incident_responder` that declares the variable `log_bucket` = `\"orders\"`; is triggered by the schedule \"*/15 * * * *\" and then runs the steps `aggregate_counts` and `aggregate_counts`; defines the step `aggregate_counts`, which logs \"New user onboarded successfully\"; calls the action `write_output` with `log_bucket`; checks whether `log_bucket > log_bucket` and if so calls the action `upsert_dest`; otherwise.\n\nStep by step:\n- Declares the variable `log_bucket` = `\"orders\"`\n- Is triggered by the schedule \"*/15 * * * *\" and then runs the steps `aggregate_counts` and `aggregate_counts`\n- Defines the step `aggregate_counts`, which logs \"New user onboarded successfully\"; calls the action `write_output` with `log_bucket`; checks whether `log_bucket > log_bucket` and if so calls the action `upsert_dest`; otherwise",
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
     "task": "bugfix",
     "style": "keyword_typo",
     "instruction": "Find and fix the bug in this WorkflowDSL workflow. Return the corrected code.\n```\nworkflow user_onboarding {\n  step check_counts {\n    retry 1 times {\n      call check_counts . severity ( ) ;\n      retry 2 times {\n      }\n    }\n  }\n  on schedule ( \"alert.fired\" ) {\n    run check_counts ;\n    urn check_counts ;\n  }\n  on message ( \"Data fetched\" ) {\n    run check_counts ;\n    run check_counts ;\n    run check_counts ;\n    run check_counts ;\n  }\n}\n```",
     "response": "workflow user_onboarding {\n  step check_counts {\n    retry 1 times {\n      call check_counts . severity ( ) ;\n      retry 2 times {\n      }\n    }\n  }\n  on schedule ( \"alert.fired\" ) {\n    run check_counts ;\n    run check_counts ;\n  }\n  on message ( \"Data fetched\" ) {\n    run check_counts ;\n    run check_counts ;\n    run check_counts ;\n    run check_counts ;\n  }\n}",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "keyword_typo",
     "error": "No terminal matches 'u' in the current parser context, at line 11 col 5",
     "ast_depth": 7
    },
    {
     "task": "bugfix",
     "style": "keyword_typo",
     "instruction": "Find and fix the bug in this WorkflowDSL workflow. Return the corrected code.\n```\nworkflow incident_responder {\n  var log_bucket = \"orders\" ;\n  on schedule ( \"*/15 * * * *\" ) {\n    run aggregate_counts ;\n    run aggregate_counts ;\n  }\n  step aggregate_counts {\n    lo \"New user onboarded successfully\" ;\n    action write_output ( log_bucket ) ;\n    if ( log_bucket > log_bucket ) {\n      action upsert_dest ( ) ;\n    }\n    else {\n    }\n  }\n}\n```",
     "response": "workflow incident_responder {\n  var log_bucket = \"orders\" ;\n  on schedule ( \"*/15 * * * *\" ) {\n    run aggregate_counts ;\n    run aggregate_counts ;\n  }\n  step aggregate_counts {\n    log \"New user onboarded successfully\" ;\n    action write_output ( log_bucket ) ;\n    if ( log_bucket > log_bucket ) {\n      action upsert_dest ( ) ;\n    }\n    else {\n    }\n  }\n}",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "keyword_typo",
     "error": "No terminal matches '\"' in the current parser context, at line 8 col 8",
     "ast_depth": 8
    },
    {
     "task": "bugfix",
     "style": "missing_token",
     "instruction": "This WorkflowDSL workflow is rejected with the error \"No terminal matches '}' in the current parser context, at line 4 col 18\". Fix it and return the corrected code.\n```\nworkflow log_aggregator {\n  on message ( \"Triage complete\" ) {\n    run currency_etl ;\n    run escalate }\n    step escalate {\n      action write_output ( ) ;\n    }\n    step send_receipt {\n      action write_output ( true ) ;\n    }\n    step currency_etl {\n      log \"Count check done\" ;\n    }\n    notify slack {\n      message \"Data Quality Report\" ;\n    }\n    var user_source = true ;\n  }\n```",
     "response": "workflow log_aggregator {\n  on message ( \"Triage complete\" ) {\n    run currency_etl ;\n    run escalate ;\n  }\n  step escalate {\n    action write_output ( ) ;\n  }\n  step send_receipt {\n    action write_output ( true ) ;\n  }\n  step currency_etl {\n    log \"Count check done\" ;\n  }\n  notify slack {\n    message \"Data Quality Report\" ;\n  }\n  var user_source = true ;\n}",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "missing_token",
     "error": "No terminal matches '}' in the current parser context, at line 4 col 18",
     "ast_depth": 7
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following WorkflowDSL workflow so that it is a workflow named `user_onboarding` that defines the step `check_counts`, which retries up to 1 times: calls `check_counts.severity`; retries up to 2 times; is triggered by the schedule \"alert.fired\" and then runs the steps `check_counts` and `check_counts`; is triggered by messages on \"Data fetched\" and then runs the steps `check_counts`, `check_counts`, `check_counts` and `check_counts`.\n```\nworkflow user_onboarding {\n  step check_counts {\n    retry 1 times {\n      call check_counts . severity ( ) ;\n      retry 2 times {\n      }\n    }\n  }\n  on schedule ( \"alert.fired\" ) {\n    run check_counts ;\n```",
     "response": "workflow user_onboarding {\n  step check_counts {\n    retry 1 times {\n      call check_counts . severity ( ) ;\n      retry 2 times {\n      }\n    }\n  }\n  on schedule ( \"alert.fired\" ) {\n    run check_counts ;\n    run check_counts ;\n  }\n  on message ( \"Data fetched\" ) {\n    run check_counts ;\n    run check_counts ;\n    run check_counts ;\n    run check_counts ;\n  }\n}",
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
     "instruction": "Complete the following WorkflowDSL workflow so that it is a workflow named `data_quality_check` that defines the step `bucket_paginate`, which retries up to 2 times; calls the action `cache_result`; calls the action `transform_payload`; calls the action `api_sync` with `\"fraud_detector_v2\"`; defines the step `service_process`, which logs \"Load complete\"; calls the action `emit_event` with `\"Welcome to the platform\"`; retries up to 3 times: calls the action `write_output`; declares the variable `max_retries` = `1`.\n```\nworkflow data_quality_check {\n  step bucket_paginate {\n    retry 2 times {\n    }\n    action cache_result ( ) ;\n    action transform_payload ( ) ;\n    action api_sync ( \"fraud_detector_v2\" ) ;\n  }\n  step service_process {\n    log \"Load complete\" ;\n```",
     "response": "workflow data_quality_check {\n  step bucket_paginate {\n    retry 2 times {\n    }\n    action cache_result ( ) ;\n    action transform_payload ( ) ;\n    action api_sync ( \"fraud_detector_v2\" ) ;\n  }\n  step service_process {\n    log \"Load complete\" ;\n    action emit_event ( \"Welcome to the platform\" ) ;\n    retry 3 times {\n      action write_output ( ) ;\n    }\n  }\n  var max_retries = 1 ;\n}",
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
    }
   ]
  },
  {
   "graph": {
    "nodes": [
     {
      "id": "start",
      "hits": 99,
      "depth": 0,
      "alts": 2
     },
     {
      "id": "query",
      "hits": 159,
      "depth": 1,
      "alts": 128
     },
     {
      "id": "from_clause",
      "hits": 159,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "group_clause",
      "hits": 81,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "having_clause",
      "hits": 67,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "join_clause",
      "hits": 95,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "limit_clause",
      "hits": 84,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "order_clause",
      "hits": 86,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "select_clause",
      "hits": 159,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "where_clause",
      "hits": 82,
      "depth": 2,
      "alts": 1
     },
     {
      "id": "with_clause",
      "hits": 51,
      "depth": 2,
      "alts": 2
     },
     {
      "id": "column_list",
      "hits": 159,
      "depth": 3,
      "alts": 2
     },
     {
      "id": "condition",
      "hits": 381,
      "depth": 3,
      "alts": 9
     },
     {
      "id": "cte_def",
      "hits": 54,
      "depth": 3,
      "alts": 1
     },
     {
      "id": "expr",
      "hits": 1528,
      "depth": 3,
      "alts": 6
     },
     {
      "id": "join_type",
      "hits": 95,
      "depth": 3,
      "alts": 5
     },
     {
      "id": "offset_clause",
      "hits": 4,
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
      "hits": 254,
      "depth": 3,
      "alts": 3
     },
     {
      "id": "agg_expr",
      "hits": 175,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "alias",
      "hits": 305,
      "depth": 4,
      "alts": 1
     },
     {
      "id": "arith_op",
      "hits": 43,
      "depth": 4,
      "alts": 4
     },
     {
      "id": "column_expr",
      "hits": 429,
      "depth": 4,
      "alts": 3
     },
     {
      "id": "column_ref",
      "hits": 912,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "compare_op",
      "hits": 142,
      "depth": 4,
      "alts": 7
     },
     {
      "id": "func_expr",
      "hits": 91,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "literal",
      "hits": 265,
      "depth": 4,
      "alts": 6
     },
     {
      "id": "logical_op",
      "hits": 41,
      "depth": 4,
      "alts": 2
     },
     {
      "id": "order_dir",
      "hits": 89,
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
      "hits": 175,
      "depth": 5,
      "alts": 2
     },
     {
      "id": "agg_func",
      "hits": 175,
      "depth": 5,
      "alts": 5
     },
     {
      "id": "expr_list",
      "hits": 50,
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
    "pairs": 494,
    "programs": 99,
    "train": 444,
    "val": 50,
    "skeletons": 120,
    "rejected": 21,
    "acceptance": 82.5,
    "coverage": 100.0,
    "coverage_k": 100.0,
    "min_hits": 3,
    "constructs": 119,
    "alt_coverage": 80.56,
    "precision": 100.0,
    "recall": 90.6,
    "jaccard": 0.2817,
    "shapes": 99,
    "seed_vocab": 97.3,
    "idiom": 100.0,
    "distinct3": 0.6739
   },
   "tasks": {
    "generate": 198,
    "explain": 99,
    "bugfix": 98,
    "complete": 99
   },
   "rejections": {
    "unrealistic_size": 19,
    "semantic": 2
   },
   "bug_kinds": {
    "missing_token": 35,
    "keyword_typo": 38,
    "value_out_of_range": 22,
    "duplicate_name": 3
   },
   "constructs": {
    "agg_arg": 175,
    "agg_arg -> '*'": 6,
    "agg_arg -> expr": 169,
    "agg_expr": 175,
    "agg_func": 175,
    "agg_func -> 'AVG'": 32,
    "agg_func -> 'COUNT'": 62,
    "agg_func -> 'MAX'": 20,
    "agg_func -> 'MIN'": 21,
    "agg_func -> 'SUM'": 40,
    "alias": 305,
    "arith_op": 43,
    "arith_op -> '*'": 7,
    "arith_op -> '+'": 16,
    "arith_op -> '-'": 8,
    "arith_op -> '/'": 12,
    "column_expr": 429,
    "column_expr -> '*'": 45,
    "column_expr -> alias": 131,
    "column_expr -> expr": 384,
    "column_list": 159,
    "column_list -> repeat(',' column_expr)": 124,
    "column_ref": 912,
    "column_ref -> '.'": 635,
    "compare_op": 142,
    "compare_op -> '!='": 10,
    "compare_op -> '<'": 7,
    "compare_op -> '<='": 9,
    "compare_op -> '<>'": 9,
    "compare_op -> '='": 72,
    "compare_op -> '>'": 22,
    "compare_op -> '>='": 13,
    "condition": 381,
    "condition -> '('": 53,
    "condition -> ')'": 53,
    "condition -> 'AND'": 19,
    "condition -> 'BETWEEN'": 19,
    "condition -> 'IN'": 29,
    "condition -> 'IS'": 75,
    "condition -> 'LIKE'": 20,
    "condition -> 'NOT'": 81,
    "condition -> 'NULL'": 75,
    "condition -> ESCAPED_STRING": 20,
    "condition -> compare_op": 142,
    "condition -> condition": 96,
    "condition -> expr": 285,
    "condition -> logical_op": 41,
    "condition -> value_list": 29,
    "cte_def": 54,
    "expr": 1528,
    "expr -> '('": 42,
    "expr -> ')'": 42,
    "expr -> agg_expr": 175,
    "expr -> arith_op": 43,
    "expr -> column_ref": 912,
    "expr -> expr": 85,
    "expr -> func_expr": 91,
    "expr -> literal": 265,
    "expr_list": 50,
    "expr_list -> repeat(',' expr)": 3,
    "from_clause": 159,
    "func_expr": 91,
    "func_expr -> expr_list": 50,
    "group_clause": 81,
    "group_clause -> repeat(',' expr)": 43,
    "having_clause": 67,
    "join_clause": 95,
    "join_type": 95,
    "join_type -> 'CROSS'": 6,
    "join_type -> 'FULL OUTER'": 11,
    "join_type -> 'INNER'": 45,
    "join_type -> 'LEFT'": 28,
    "join_type -> 'RIGHT'": 5,
    "limit_clause": 84,
    "limit_clause -> offset_clause": 4,
    "literal": 265,
    "literal -> 'FALSE'": 10,
    "literal -> 'NULL'": 18,
    "literal -> 'TRUE'": 27,
    "literal -> ESCAPED_STRING": 100,
    "literal -> FLOAT": 21,
    "literal -> INT": 89,
    "logical_op": 41,
    "logical_op -> 'AND'": 35,
    "logical_op -> 'OR'": 6,
    "offset_clause": 4,
    "order_clause": 86,
    "order_clause -> repeat(',' order_item)": 6,
    "order_dir": 89,
    "order_dir -> 'ASC'": 6,
    "order_dir -> 'DESC'": 83,
    "order_item": 92,
    "order_item -> order_dir": 89,
    "query": 159,
    "query -> group_clause": 81,
    "query -> having_clause": 67,
    "query -> limit_clause": 84,
    "query -> order_clause": 86,
    "query -> repeat(join_clause)": 88,
    "query -> where_clause": 82,
    "query -> with_clause": 51,
    "select_clause": 159,
    "select_clause -> select_modifier": 21,
    "select_modifier": 21,
    "select_modifier -> 'ALL'": 5,
    "select_modifier -> 'DISTINCT'": 16,
    "start": 99,
    "start -> ';'": 92,
    "table_ref": 254,
    "table_ref -> '('": 6,
    "table_ref -> ')'": 6,
    "table_ref -> NAME": 248,
    "table_ref -> alias": 174,
    "table_ref -> query": 6,
    "value_list": 29,
    "value_list -> repeat(',' expr)": 18,
    "where_clause": 82,
    "with_clause": 51,
    "with_clause -> repeat(',' cte_def)": 3
   },
   "samples": [
    {
     "task": "generate",
     "style": "expert",
     "instruction": "Produce an idiomatic QueryDSL query that returns the columns `a.region AS value_e, revenue, s` from `events_t` aliased as `user_oi`, full outer joined with `orders` on `total_sold.user_id = u.transaction_id OR timestamp.transaction_id IS NOT NULL`, keeping only rows where `(id) <= \"premium\"`. Code only, no commentary.",
     "response": "SELECT a . region AS value_e , revenue , s FROM events_t AS user_oi FULL OUTER JOIN orders ON total_sold . user_id = u . transaction_id OR timestamp . transaction_id IS NOT NULL WHERE SUM ( id ) <= \"premium\" ;",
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
     "task": "generate",
     "style": "expert",
     "instruction": "QueryDSL: implement a query that returns the columns `*, e` from `orders` aliased as `customer_readings`, inner joined with `customers` aliased as `orders` on `AVG (products.active) = t.timestamp`, grouped by `(sold_a.audit_log)`, sorted by `action.value_location DESC`, returning at most 25 rows. Return only the code.",
     "response": "SELECT * , e FROM orders AS customer_readings INNER JOIN customers AS orders ON AVG ( products . active ) = t . timestamp GROUP BY ( sold_a . audit_log ) ORDER BY action . value_location DESC LIMIT 25 ;",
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
     "task": "generate",
     "style": "terse",
     "instruction": "Create a QueryDSL query that returns the columns `(s.sensor_id) AS r` from `monthly_revenue` aliased as `o`, full outer joined with `monthly_revenue` aliased as `o` on `month.region_id IN (9999) AND NOT SUM (avg_score.quantity) > user_id`, grouped by `timestamp, \"update\" + name.region_id`.",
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
     "style": "detailed",
     "instruction": "I need a QueryDSL query with this behaviour:\n- The columns `total_sold AS e, total_sold.score, SUM (avg_value.timestamp)`\n- `monthly_revenue`\n- Inner joined with `sensors` aliased as `e` on `status = min_value`\n- Returning at most 6089 rows",
     "response": "SELECT total_sold AS e , total_sold . score , SUM ( avg_value . timestamp ) FROM monthly_revenue INNER JOIN sensors AS e ON status = min_value GROUP BY revenue . product_id , MONTH ( o ) , avg_score . id , created_at . tier HAVING ( COUNT ( orders_name . value ) IS NOT NULL ) LIMIT 6089 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 0.7,
     "bug_kind": null,
     "error": null,
     "ast_depth": 9
    },
    {
     "task": "explain",
     "style": "explain",
     "instruction": "Describe the behaviour of the following QueryDSL query.\n```\nSELECT ( oi ) FROM customers AS customer_count GROUP BY location_product . region HAVING c . status + revenue_location > order_items ORDER BY regions . status ASC ;\n```",
     "response": "This QueryDSL code is a query that returns the columns `(oi)` from `customers` aliased as `customer_count`, grouped by `location_product.region`, keeping groups where `c.status + revenue_location > order_items`, sorted by `regions.status ASC`.\n\nStep by step:\n- The columns `(oi)`\n- `customers` aliased as `customer_count`",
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
     "task": "explain",
     "style": "explain",
     "instruction": "Explain what this QueryDSL code does:\n```\nSELECT total_sold . amount , transactions . sensor_id AS min_value , * FROM avg_value AS avg_score HAVING o . tier <> FALSE ;\n```",
     "response": "This QueryDSL code is a query that returns the columns `total_sold.amount, transactions.sensor_id AS min_value, *` from `avg_value` aliased as `avg_score`, keeping groups where `o.tier <> FALSE`.\n\nStep by step:\n- The columns `total_sold.amount, transactions.sensor_id AS min_value, *`\n- `avg_value` aliased as `avg_score`",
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
     "task": "bugfix",
     "style": "keyword_typo",
     "instruction": "This QueryDSL query is rejected with the error \"No terminal matches 'H' in the current parser context, at line 1 col 129\". Fix it and return the corrected code.\n```\nSELECT action . product_id , COUNT ( t . name ) , created_at . avg_value FROM users AS action_id WHERE ( \"delete\" IS NOT NULL ) HAVIN \"active\" > \"create\" LIMIT 547 ;\n```",
     "response": "SELECT action . product_id , COUNT ( t . name ) , created_at . avg_value FROM users AS action_id WHERE ( \"delete\" IS NOT NULL ) HAVING \"active\" > \"create\" LIMIT 547 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "keyword_typo",
     "error": "No terminal matches 'H' in the current parser context, at line 1 col 129",
     "ast_depth": 9
    },
    {
     "task": "bugfix",
     "style": "keyword_typo",
     "instruction": "Find and fix the bug in this QueryDSL query. Return the corrected code.\n```\nSELECT ALL MIN ( revenue . sensor_id ) , SUM ( t_tier ) AS avg_c , customer_count . user_id FROM events AS o WHERE \"update\" IS NOT NULL AND o . active IS NULL ORDER BY user_id . amount - location DSEC LIMIT 6166 ;\n```",
     "response": "SELECT ALL MIN ( revenue . sensor_id ) , SUM ( t_tier ) AS avg_c , customer_count . user_id FROM events AS o WHERE \"update\" IS NOT NULL AND o . active IS NULL ORDER BY user_id . amount - location DESC LIMIT 6166 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 1.0,
     "bug_kind": "keyword_typo",
     "error": "No terminal matches 'D' in the current parser context, at line 1 col 197",
     "ast_depth": 9
    },
    {
     "task": "bugfix",
     "style": "value_out_of_range",
     "instruction": "This QueryDSL query is rejected with the error \"[value_range] limit_clause value 10041.0 out of range [1, 10000]\". Fix it and return the corrected code.\n```\nSELECT user_id AS avg_value , c . audit_log FROM timestamp_value AS p GROUP BY action , at_p ( peak_value . transactions_events ) , MONTH ( ( oi ) ) ORDER BY user_s . users_name DESC LIMIT 10041 ;\n```",
     "response": "SELECT user_id AS avg_value , c . audit_log FROM timestamp_value AS p GROUP BY action , at_p ( peak_value . transactions_events ) , MONTH ( ( oi ) ) ORDER BY user_s . users_name DESC LIMIT 20 ;",
     "checks": {
      "parse": true,
      "semantic": true,
      "roundtrip": true,
      "unique": true
     },
     "precision": 1.0,
     "recall": 0.933,
     "bug_kind": "value_out_of_range",
     "error": "[value_range] limit_clause value 10041.0 out of range [1, 10000]",
     "ast_depth": 8
    },
    {
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following QueryDSL query so that it is a query that returns the columns `action.product_id, COUNT (t.name), created_at.avg_value` from `users` aliased as `action_id`, keeping only rows where `(\"delete\" IS NOT NULL)`, keeping groups where `\"active\" > \"create\"`, returning at most 547 rows.\n```\nSELECT action . product_id , COUNT ( t . name )\n```",
     "response": "SELECT action . product_id , COUNT ( t . name ) , created_at . avg_value FROM users AS action_id WHERE ( \"delete\" IS NOT NULL ) HAVING \"active\" > \"create\" LIMIT 547 ;",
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
     "task": "complete",
     "style": "complete",
     "instruction": "Complete the following QueryDSL query so that it is a query that returns the columns `(amount.timestamp_transactions) AS revenue, id, 9999, p.status, timestamp` from `orders` aliased as `user_location`, grouped by `MONTH (t)`, sorted by `user_id.amount DESC`, returning at most 8811 rows.\n```\nSELECT SUM ( amount . timestamp_transactions ) AS revenue , id , 9999 , p . status , timestamp FROM\n```",
     "response": "SELECT SUM ( amount . timestamp_transactions ) AS revenue , id , 9999 , p . status , timestamp FROM orders AS user_location GROUP BY MONTH ( t ) ORDER BY user_id . amount DESC LIMIT 8811 ;",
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
  }
 }
};
