CREATE TABLE "subscriptions" ("subscription_id" BIGINT, "customer_id" BIGINT, "plan_id" BIGINT, "started_on" DATE, "mrr" DOUBLE, "churned" BOOLEAN);
CREATE TABLE "customers" ("customer_id" BIGINT, "company" VARCHAR, "country" VARCHAR);
CREATE TABLE "plans" ("plan_id" BIGINT, "name" VARCHAR);
