# ADR 8: Shared database with tenant isolation
Status: accepted

## Context
PolicyDesk serves multiple organisations (tenants) with small per-tenant data, one small team, and a zero-budget local/pilot setup.

## Options
One database per customer; one schema per customer; one shared database where every row carries `tenant_id`.

## Decision
One shared database with `tenant_id` on every business table, mandatory `tenant_id` filters in repository queries, `tenant_id` in cache keys, and automated cross-tenant isolation tests (with PostgreSQL Row Level Security as the second lock at scale).

## Consequences
Simple to run one migration, one connection pool, and one backup, whereas per-customer databases multiply migration failures and file/connection management as tenants grow. The main risk—a missed `WHERE tenant_id = ?` bug leaking data—is answered by centralizing queries, enforcing tenant-isolation tests on every endpoint, and adding database-level RLS on PostgreSQL.

## Revisit when
An enterprise customer contractually requires physical database or regional isolation, or one large customer's writes or backup size degrades others.
