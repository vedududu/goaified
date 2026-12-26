-- Creates the empty tables. 02_seed.sql fills them.

CREATE TABLE employees (
    id          INT PRIMARY KEY,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL UNIQUE,
    phone       TEXT NOT NULL,
    department  TEXT NOT NULL,
    manager     TEXT,
    salary      INT NOT NULL
);

CREATE TABLE leave_balances (
    employee_id INT NOT NULL REFERENCES employees(id),
    leave_type  TEXT NOT NULL,
    total_days  INT NOT NULL CHECK (total_days >= 0),
    used_days   INT NOT NULL CHECK (used_days >= 0),
    PRIMARY KEY (employee_id, leave_type)
);

CREATE TABLE it_assets (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL REFERENCES employees(id),
    asset_type  TEXT NOT NULL,
    model       TEXT,
    status      TEXT NOT NULL CHECK (status IN ('requested', 'approved', 'assigned', 'returned')),
    assigned_on DATE
);

CREATE TABLE tickets (
    id          SERIAL PRIMARY KEY,
    employee_id INT NOT NULL REFERENCES employees(id),
    category    TEXT NOT NULL CHECK (category IN ('IT', 'HR')),
    title       TEXT NOT NULL,
    description TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_progress', 'resolved')),
    created_at  TIMESTAMP NOT NULL DEFAULT now()
);
