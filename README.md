# CS348 Inventory Management System

## Project Overview

This project is a web-based inventory management application developed using Python, Flask, SQLite, HTML, and CSS. It allows users to manage products and generate filtered inventory reports.

## Features

- Add, edit, and delete products.
- Dynamically retrieve product categories from the database.
- Filter products by category, price, and quantity.
- Calculate total inventory quantity and value.
- Protect SQL queries using parameterized statements.
- Support report queries using database indexes.
- Manage transactions using explicit commit and rollback operations.
- Support concurrent database readers and writers using SQLite WAL mode.

## Database Design

The database consists of two relational tables:

- `categories`: Stores category IDs and unique category names.
- `products`: Stores product information and references the categories table through a foreign key.

Primary keys, foreign keys, unique constraints, and check constraints help maintain database integrity.

## SQL Injection Protection

The application uses parameterized SQL statements to separate user input from executable SQL. Server-side validation ensures that numerical values and category selections are valid.

Dynamic report queries use predefined column names and comparison operators, while user-provided values are passed separately as parameters.

## Database Indexes

The application uses database indexes to improve the efficiency of inventory report queries and reduce unnecessary table scans as the database grows.

| Index | Purpose |
|---|---|
| `idx_products_category` | Supports filtering products by category. |
| `idx_products_price` | Supports minimum and maximum price range queries. |
| `idx_products_quantity` | Supports quantity range queries and low-stock reports. |
| `idx_products_name` | Supports alphabetical ordering of inventory reports. |

SQLite also provides efficient indexed access through the primary keys of both tables and the unique constraint on category names. These support product lookups, table joins, and the dynamic retrieval of categories for dropdown menus.

Each index was selected based on the application's existing queries and reporting features. Although indexes improve query efficiency, they require additional storage and maintenance during insert, update, and delete operations. SQLite's query optimizer determines which indexes to use based on the query being executed.

## Transactions and Concurrency

The application uses explicit transaction management to maintain database consistency and support concurrent access. Read transactions begin with `BEGIN`, while write transactions begin with `BEGIN IMMEDIATE` to acquire write access before modifying data.

Successful transactions are committed, while failed transactions are rolled back to prevent incomplete changes from being saved. Database connections are closed after each transaction.

SQLite's Write-Ahead Logging (WAL) mode allows multiple users to read the database while another user performs a write operation. Read transactions maintain a consistent snapshot of the database, preventing users from accessing uncommitted changes.

SQLite serializes write transactions, allowing only one active writer at a time. A five-second busy timeout allows transactions to wait for temporary database locks to be released.

This isolation strategy was selected because the application prioritizes accurate and consistent inventory data while supporting concurrent reporting and inventory management operations.

## Installation

1. Create and activate a Python virtual environment.
2. Install dependencies using `pip install -r requirements.txt`.
3. Run `python app.py`.
4. Open http://127.0.0.1:5000 in a web browser.

## AI Usage

AI was not used in any way during this project.