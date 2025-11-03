from pydantic import BaseModel, Field

class MetaDataAgentOutput(BaseModel):
    system: str = Field(
        ...,
        description="Which system? (PeopleNaveeX, SAP B1, Custom, or Unknown)"
    )
    module: str = Field(
        ...,
        description="Which module? (Payroll, Timekeeping, Employee, Accounts Receivable, HR, or Unknown)"
    )
    version: str = Field(
        ...,
        description="Software version mentioned (e.g., '17.8.6.47' or 'Unknown')"
    )
    topics: list[str] = Field(
        ...,
        description="List 3-5 key topics (e.g., ['GL mapping', 'payroll', 'contributions', 'loans', ...])"
    )
    chunk_type: str = Field(
        ...,
        description='Is this "text", "table", "code block", or "formula"?'
    )