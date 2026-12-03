"""The Blueprint: everything dash2pipe infers from one screenshot.

Everything here is an inference. ``source`` says whether a metric was read directly
from the screenshot ("seen") or guessed from context ("guessed").
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Observed(BaseModel):
    """A number as it appears on screen: the raw text and its parsed value."""

    raw: str
    value: float | None = None


class Column(BaseModel):
    name: str
    type: Literal["int", "float", "text", "date", "bool"]
    role: Literal["key", "measure", "dimension"]


class Table(BaseModel):
    name: str
    kind: Literal["fact", "dim"]
    columns: list[Column]

    @model_validator(mode="after")
    def _unique_columns(self) -> "Table":
        if not self.columns:
            raise ValueError(f"table {self.name!r} has no columns")
        names = [c.name for c in self.columns]
        if len(names) != len(set(names)):
            raise ValueError(f"duplicate column names in table {self.name!r}")
        return self


class Join(BaseModel):
    left: str  # "table.column"
    right: str  # "table.column"


class Metric(BaseModel):
    name: str
    definition: str
    aggregation: Literal["sum", "count", "avg", "ratio", "other"]
    table: str
    column: str | None = None
    sql: str  # a single SELECT returning one number
    filters: str | None = None
    observed: Observed | None = None
    confidence: Literal["high", "medium", "low"]
    source: Literal["seen", "guessed"]


class MetricCheck(BaseModel):
    """Result of comparing one metric's SQL, run on the synthetic data, with the screenshot."""

    name: str
    status: Literal["match", "mismatch", "unchecked", "sql_invalid"]
    expected: float | None = None
    actual: float | None = None
    detail: str = ""


class Blueprint(BaseModel):
    title: str
    is_dashboard: bool
    reason: str | None = None
    tables: list[Table] = Field(default_factory=list)
    joins: list[Join] = Field(default_factory=list)
    metrics: list[Metric] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique_names(self) -> "Blueprint":
        tables = [t.name for t in self.tables]
        if len(tables) != len(set(tables)):
            raise ValueError("duplicate table names")
        metrics = [m.name for m in self.metrics]
        if len(metrics) != len(set(metrics)):
            raise ValueError("duplicate metric names")
        return self
