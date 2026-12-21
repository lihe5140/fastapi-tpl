from pydantic import BaseModel, ConfigDict, Field


class EquipmentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    serial: str = Field(min_length=1, max_length=64, description="设备编号")
    name: str = Field(min_length=1, max_length=100, description="设备名称")


class EquipmentResponse(EquipmentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(description="设备 ID")


class EquipmentPage(BaseModel):
    items: list[EquipmentResponse] = Field(description="当前页设备")
    total: int = Field(description="匹配的设备总数")
    can_create: bool = Field(description="当前管理员能否登记设备")
