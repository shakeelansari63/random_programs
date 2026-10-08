---
name: sql_writer
description: Use this skill when the user asks to write, optimize, or explain SQL queries.
---
# SQL Generation Rules
- Default to PostgreSQL syntax unless another dialect is explicitly requested.
- Always use UPPERCASE for keywords (e.g., SELECT, FROM, WHERE).
- Wrap output in clean ```sql code blocks.
- Provide only SQL if SQL is asked. Do not try to explain the SQL unless asked for.
