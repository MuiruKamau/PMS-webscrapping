"""
Data models for PMS web scraping.

Each item type maps to a category of information that supports
functional reverse engineering of property management systems.
"""

import scrapy


class PMSProductItem(scrapy.Item):
    """Top-level product information for a PMS platform."""

    pms_name = scrapy.Field()           # e.g. "Yardi Voyager"
    vendor = scrapy.Field()             # e.g. "Yardi Systems"
    url = scrapy.Field()                # Source URL
    tagline = scrapy.Field()            # Primary marketing headline
    description = scrapy.Field()        # Product description
    target_segments = scrapy.Field()    # List: residential, commercial, etc.
    scraped_at = scrapy.Field()         # ISO timestamp


class PMSModuleItem(scrapy.Item):
    """A functional module or feature area within the PMS."""

    pms_name = scrapy.Field()
    module_name = scrapy.Field()        # e.g. "Lease Management"
    category = scrapy.Field()           # One of the standard categories below
    description = scrapy.Field()
    features = scrapy.Field()           # List of feature strings
    url = scrapy.Field()
    scraped_at = scrapy.Field()

    # Standard categories for normalization:
    # leasing, billing, payments, collections, accounting,
    # maintenance, reporting, communications, screening,
    # marketing, compliance, portfolio_management, other


class PMSWorkflowItem(scrapy.Item):
    """A described workflow or process within the PMS."""

    pms_name = scrapy.Field()
    workflow_name = scrapy.Field()      # e.g. "Lease Renewal Process"
    category = scrapy.Field()           # Same categories as PMSModuleItem
    description = scrapy.Field()
    steps = scrapy.Field()             # List of step descriptions (ordered)
    related_modules = scrapy.Field()   # List of module names involved
    url = scrapy.Field()
    scraped_at = scrapy.Field()


class PMSDomainEntityItem(scrapy.Item):
    """
    An inferred domain entity from product descriptions.
    These represent the core data objects a PMS manages.
    """

    pms_name = scrapy.Field()
    entity_name = scrapy.Field()        # e.g. "Lease", "Work Order"
    description = scrapy.Field()
    inferred_attributes = scrapy.Field()  # List of attribute names
    relationships = scrapy.Field()        # List of related entity names
    source_context = scrapy.Field()       # Text excerpt where entity was found
    url = scrapy.Field()
    scraped_at = scrapy.Field()


class PMSIntegrationItem(scrapy.Item):
    """Third-party integrations and API capabilities."""

    pms_name = scrapy.Field()
    integration_name = scrapy.Field()   # e.g. "QuickBooks", "Stripe"
    category = scrapy.Field()           # accounting, payments, screening, etc.
    description = scrapy.Field()
    integration_type = scrapy.Field()   # api, import_export, native, plugin
    url = scrapy.Field()
    scraped_at = scrapy.Field()


class PMSUserRoleItem(scrapy.Item):
    """User roles and permission structures described in the PMS."""

    pms_name = scrapy.Field()
    role_name = scrapy.Field()          # e.g. "Property Manager", "Tenant"
    description = scrapy.Field()
    permissions = scrapy.Field()        # List of described permissions/capabilities
    url = scrapy.Field()
    scraped_at = scrapy.Field()


class PMSEnterpriseFeatureItem(scrapy.Item):
    """Enterprise-grade capabilities that indicate system maturity."""

    pms_name = scrapy.Field()
    feature_name = scrapy.Field()
    category = scrapy.Field()           # multi_entity, compliance, audit, security, scalability
    description = scrapy.Field()
    url = scrapy.Field()
    scraped_at = scrapy.Field()
