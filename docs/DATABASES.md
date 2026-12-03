# PenScript backend: databases without SQL

PenScript includes a beginner-friendly local database layer powered internally by SQLite. You do not write SQL to create tables, add records, or read records.

```penscript
make database be "app.db"

create table users with name text, age number
add record to users with name "Alex", age 15
add record to users with name "Sam", age 16

find all records in users as people
say people
```

The database file is created automatically. Records are stored persistently between program runs. Supported field types currently include `text`, `number`, `integer`, `whole number`, `decimal`, and `boolean` (also written as `yes or no`).

## Current limits

This is the first database milestone: create a table, add records, and read all records. Filtering, updating, deleting, relationships, migrations, connection pooling, and production deployment are not implemented yet. Table and field names are validated, and record values are passed as parameters rather than being combined into executable SQL.
