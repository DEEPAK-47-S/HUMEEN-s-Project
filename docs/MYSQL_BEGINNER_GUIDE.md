# HUMEEN OS — MySQL Beginner Guide

## 1. What is MySQL?
MySQL is an enterprise-grade relational database management system (RDBMS). HUMEEN OS uses **MySQL 8.4** exclusively across local development, automated testing, demo, and production environments to guarantee identical SQL behavior, ACID transactions, foreign key integrity, and concurrent connection pooling.

## 2. How HUMEEN OS Connects to MySQL
HUMEEN OS uses SQLAlchemy with the `pymysql` driver (`mysql+pymysql://...`).
The connection string is configured via the `DATABASE_URL` environment variable in `backend/.env`:
```env
DATABASE_URL=mysql+pymysql://<username>:<password>@<host>:<port>/<database_name>
```
If `DATABASE_URL` is missing or not a MySQL URL, the backend will fail fast at startup rather than falling back to SQLite.

## 3. Creating a Local Development Database
1. Install MySQL 8.4 Community Server.
2. Open MySQL Shell or `mysql` CLI and run:
   ```sql
   CREATE DATABASE humeen_os CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE DATABASE humeen_os_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
3. Set `DATABASE_URL` in `backend/.env` to point to `humeen_os`.

## 4. Running Database Migrations (Alembic)
From the `backend/` directory:
```bash
alembic upgrade head
```
To check the current migration version:
```bash
alembic current
```

## 5. Backing Up the Database
Use `mysqldump` before any schema change or migration:
```bash
mysqldump -h <host> -P <port> -u <username> -p --single-transaction --routines --triggers <database_name> > backup_humeen_os.sql
```

## 6. Restoring a Backup
```bash
mysql -h <host> -P <port> -u <username> -p <database_name> < backup_humeen_os.sql
```

## 7. Troubleshooting Common Connection Errors
- **`Access denied for user`**: Verify username/password in `DATABASE_URL` and ensure the user has privileges on the target schema.
- **`Can't connect to MySQL server`**: Ensure the MySQL service is running and listening on the configured port (default `3306`).
- **`Unknown database`**: Create the database first using `CREATE DATABASE ...`.
