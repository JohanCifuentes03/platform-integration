# Infrastructure database package
# Re-export models from new location
from workspace_platform.modules.identity.infrastructure.models import (
    TenantModel, 
    AccountModel, 
    IntegrationModel, 
    IntegrationToolModel,
)

# Re-export repositories from new location
from workspace_platform.modules.identity.infrastructure.repositories import (
    TenantRepository, 
    AccountRepository,
    IntegrationRepository,
)

# Re-export entities from domain for backwards compatibility
from workspace_platform.modules.identity.domain.entities import (
    Account,
    Integration,
)

__all__ = [
    # Models
    "TenantModel",
    "AccountModel",
    "IntegrationModel",
    "IntegrationToolModel",
    # Repositories
    "TenantRepository",
    "AccountRepository",
    "IntegrationRepository",
    # Entities
    "Account",
    "Integration",
]
