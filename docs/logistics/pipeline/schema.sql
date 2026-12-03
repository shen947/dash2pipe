CREATE TABLE "shipments" ("shipment_id" BIGINT, "lane_id" BIGINT, "mode_id" BIGINT, "shipped_on" DATE, "freight_cost" DOUBLE, "delayed" BOOLEAN);
CREATE TABLE "lanes" ("lane_id" BIGINT, "origin" VARCHAR, "destination" VARCHAR);
CREATE TABLE "modes" ("mode_id" BIGINT, "name" VARCHAR);
