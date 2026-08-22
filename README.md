# SQL Query Optimizer

A cost-based SQL query evaluation system that parses SQL queries, validates them, generates alternative execution plans, and estimates their execution cost in block transfers.

## Overview

The system analyzes SQL queries and determines an efficient evaluation plan based on the available database schema, indexes, buffer size, and estimated operation costs.

The goal is to simulate key aspects of a database query optimizer and demonstrate how different execution algorithms affect query performance.

## Supported Queries

The system supports queries with:

* Up to 4 tables
* No subqueries
* Attribute-only SELECT lists
* Comma-separated FROM clauses
* Conjunctive WHERE conditions
* Up to 6 WHERE conditions
* ORDER BY with at most one attribute
* No GROUP BY

## Supported Operations

### Selection

* Equality conditions
* Comparison conditions
* Complex conditions
* Index-based selection

### Indexes

* B+ tree indexes
* Hash indexes

### Join Algorithms

* Nested-loop join
* Block nested-loop join
* Index nested-loop join
* Sort-merge join
* Hash join

### Other Operations

* External merge sort
* Projection
* Full query materialization

## Query Optimization

For each query, the system:

1. Extracts query information
2. Performs syntactic validation
3. Performs semantic validation
4. Generates possible evaluation plans
5. Selects appropriate algorithms
6. Estimates the cost of each operation
7. Determines the best execution plan

The execution cost is expressed as the number of block transfers.

## Input

Schema information and database statistics are provided in JSON format, including:

* Table and attribute information
* Number of rows
* Number of blocks
* Rows per block
* Number of distinct attribute values
* Attribute uniqueness
* Available indexes
* Buffer size

## Technologies

* C++
* SQL
* JSON
* Query optimization algorithms
* Database systems

## Academic Context

Developed as a university project for the Faculty of Electrical Engineering, University of Belgrade.

The project focuses on database internals, query optimization, execution planning, indexing, join algorithms, and cost estimation.
