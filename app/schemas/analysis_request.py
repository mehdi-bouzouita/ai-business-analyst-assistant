"""HTTP input contract, separate from the generated output contract."""
from pydantic import BaseModel, ConfigDict, StringConstraints
from typing import Annotated


class AnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    business_context: Annotated[str, StringConstraints(
        strip_whitespace=True, min_length=20, max_length=12000
    )]
