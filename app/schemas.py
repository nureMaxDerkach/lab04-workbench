"""Контракти даних між агентами для проєктування схеми реляційної БД."""

from typing import Literal
from pydantic import BaseModel, Field


class Column(BaseModel):
    name: str = Field(description="Column name in snake_case")
    data_type: str = Field(description="SQL data type, e.g. BIGINT, VARCHAR(255), TIMESTAMP, BOOLEAN")
    nullable: bool = Field(description="Whether NULL values are allowed")
    is_primary_key: bool = Field(description="True if this column is part of the PRIMARY KEY")
    unique: bool = Field(description="True if this column has a UNIQUE constraint")


class ForeignKey(BaseModel):
    column: str = Field(description="Local column name in this table")
    ref_table: str = Field(description="Referenced existing table name")
    ref_column: str = Field(description="Referenced column name in the referenced table")
    on_delete: Literal["CASCADE", "RESTRICT", "SET NULL", "NO ACTION"] = Field(
        description="Referential action on delete"
    )


class Table(BaseModel):
    name: str = Field(description="Table name in snake_case (plural)")
    description: str = Field(description="Short purpose of the table")
    columns: list[Column] = Field(description="List of table columns (at least 2)")
    foreign_keys: list[ForeignKey] = Field(
        default_factory=list,
        description="Foreign keys referencing other existing tables",
    )


class DatabaseSchema(BaseModel):
    title: str = Field(description="Short title of the database schema")
    domain_summary: str = Field(description="1-2 sentence summary of the domain modeled")
    tables: list[Table] = Field(description="List of 2-10 relational tables")
    assumptions: list[str] = Field(description="Assumptions and open questions about requirements")


class NormalizationIssue(BaseModel):
    table: str = Field(description="Table name with the normalization issue")
    normal_form: Literal["1NF", "2NF", "3NF", "BCNF"] = Field(
        description="Violated normal form"
    )
    issue: str = Field(description="Concrete description of the violation")
    fix: str = Field(description="Specific change to resolve the violation")


class NormalizationReview(BaseModel):
    score: int = Field(ge=1, le=5, description="1 = severely denormalized, 5 = clean 3NF/BCNF")
    issues: list[NormalizationIssue] = Field(
        description="0-5 concrete normalization violations found in the schema"
    )
    summary: str = Field(description="Brief overall normalization assessment")


class IndexRecommendation(BaseModel):
    table: str = Field(description="Target table name")
    columns: list[str] = Field(description="Ordered list of columns in the index")
    index_type: Literal["BTREE", "HASH", "GIN", "UNIQUE"] = Field(
        description="Recommended index type"
    )
    reason: str = Field(description="Which query pattern or constraint this index optimizes")


class IndexReview(BaseModel):
    recommendations: list[IndexRecommendation] = Field(
        description="2-6 concrete index recommendations beyond primary keys"
    )
    query_notes: list[str] = Field(
        description="1-4 notes on expected query bottlenecks or partitioning"
    )


class Verdict(BaseModel):
    decision: Literal["APPROVE", "REVISE"] = Field(
        description="APPROVE if schema is ready; REVISE if changes are needed"
    )
    comments: list[str] = Field(
        description="Up to 5 specific, actionable changes for data_modeler (empty if APPROVE)"
    )
