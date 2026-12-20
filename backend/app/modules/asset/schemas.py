from pydantic import BaseModel, ConfigDict, Field


class AssetCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100, description="资产名称")


class AssetResponse(AssetCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(description="资产 ID")


class AssetPage(BaseModel):
    items: list[AssetResponse] = Field(description="当前页资产")
    total: int = Field(description="匹配的资产总数")
    can_create: bool = Field(description="当前管理员能否登记资产")
