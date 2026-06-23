from fastapi import APIRouter

from app.models import INDUSTRY_LABELS, LEVEL_LABELS, ROLE_LABELS, Industry, Level, Role
from app.schemas import IndustryOption, RoleOption

router = APIRouter(prefix="/api/meta", tags=["meta"])


@router.get("/roles", response_model=list[RoleOption])
async def list_roles() -> list[RoleOption]:
    options: list[RoleOption] = []
    for role in Role:
        for level in Level:
            level_label = LEVEL_LABELS[level]
            role_label = ROLE_LABELS[role]
            label = f"{level_label} {role_label}".strip() if level_label else role_label
            options.append(
                RoleOption(
                    role=role,
                    level=level,
                    value=f"{role.value}:{level.value}",
                    label=label,
                )
            )
    return options


@router.get("/industries", response_model=list[IndustryOption])
async def list_industries() -> list[IndustryOption]:
    return [
        IndustryOption(value=industry, label=INDUSTRY_LABELS[industry]) for industry in Industry
    ]
