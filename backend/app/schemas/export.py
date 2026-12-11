from typing import List, Optional
from pydantic import BaseModel, Field


class ExportRequest(BaseModel):
    paper_ids: List[int] = Field(..., min_items=1, max_items=50)
    export_format: str = Field("pdf", description="pdf | docx | markdown | csv | json | bibtex | ris")
    include_sections: bool = Field(True)
    include_tables: bool = Field(True)
    include_references: bool = Field(True)
