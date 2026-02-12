"""
Base spider with shared parsing utilities for PMS product pages.

All platform-specific spiders inherit from BasePMSSpider and override
the start_urls, allowed_domains, and platform-specific selectors.
"""

import re
from datetime import datetime, timezone

import scrapy

from pms_scraper.items import (
    PMSDomainEntityItem,
    PMSEnterpriseFeatureItem,
    PMSIntegrationItem,
    PMSModuleItem,
    PMSProductItem,
    PMSUserRoleItem,
    PMSWorkflowItem,
)

# Keywords used to infer domain entities from text
DOMAIN_ENTITY_KEYWORDS = {
    "Property": ["property", "properties", "building", "buildings", "portfolio"],
    "Unit": ["unit", "units", "apartment", "suite", "space"],
    "Lease": ["lease", "leases", "leasing", "rental agreement"],
    "Tenant": ["tenant", "tenants", "resident", "residents", "renter"],
    "Owner": ["owner", "owners", "landlord", "investor"],
    "Charge": ["charge", "charges", "fee", "fees", "rent"],
    "Payment": ["payment", "payments", "transaction", "transactions"],
    "Invoice": ["invoice", "invoices", "billing", "bill"],
    "Work Order": ["work order", "work orders", "maintenance request", "service request"],
    "Vendor": ["vendor", "vendors", "contractor", "supplier"],
    "Inspection": ["inspection", "inspections", "walk-through"],
    "Applicant": ["applicant", "applicants", "application", "prospect"],
    "Document": ["document", "documents", "attachment", "file"],
    "Account": ["account", "accounts", "ledger", "gl account"],
    "Report": ["report", "reports", "analytics", "dashboard"],
    "Communication": ["communication", "message", "notification", "email", "sms"],
}

# Keywords for categorizing modules
MODULE_CATEGORY_KEYWORDS = {
    "leasing": ["leas", "rental", "applicat", "screen", "move-in", "move in"],
    "billing": ["bill", "invoic", "charge", "rent roll", "fee"],
    "payments": ["payment", "pay online", "epay", "ach", "credit card"],
    "collections": ["collect", "delinquen", "late fee", "past due", "arrear"],
    "accounting": ["account", "ledger", "journal", "gl ", "general ledger", "financial", "budget"],
    "maintenance": ["maintenan", "work order", "repair", "service request", "inspect"],
    "reporting": ["report", "analytic", "dashboard", "insight", "kpi", "benchmark"],
    "communications": ["communicat", "message", "email", "sms", "text", "notification", "portal"],
    "screening": ["screen", "background check", "credit check", "criminal"],
    "marketing": ["market", "listing", "ils ", "syndication", "website", "seo"],
    "compliance": ["complian", "regulat", "fair housing", "section 8", "hud", "affordable"],
    "portfolio_management": ["portfolio", "asset manage", "multi-property", "multi property"],
}

# Enterprise feature indicators
ENTERPRISE_KEYWORDS = {
    "multi_entity": ["multi-entity", "multi entity", "multi-property", "multi-site",
                     "portfolio-wide", "enterprise-wide", "consolidated"],
    "compliance": ["compliance", "regulatory", "audit trail", "sox", "gaap",
                   "fair housing", "section 8", "affordable housing"],
    "audit": ["audit", "audit trail", "audit log", "change tracking", "history"],
    "security": ["role-based", "rbac", "permission", "sso", "single sign-on",
                 "two-factor", "2fa", "mfa", "encryption"],
    "scalability": ["scalab", "enterprise", "large portfolio", "unlimited",
                    "cloud", "saas", "high availability"],
}

# User role indicators
ROLE_KEYWORDS = {
    "Property Manager": ["property manager", "manager role", "site manager"],
    "Tenant / Resident": ["tenant portal", "resident portal", "tenant access", "resident access"],
    "Owner / Investor": ["owner portal", "owner access", "investor portal", "investor access"],
    "Maintenance Technician": ["maintenance tech", "technician", "maintenance staff"],
    "Leasing Agent": ["leasing agent", "leasing consultant", "leasing staff"],
    "Accountant": ["accountant", "accounting role", "bookkeeper", "financial admin"],
    "Administrator": ["admin role", "administrator", "system admin", "super admin"],
}


class BasePMSSpider(scrapy.Spider):
    """
    Base spider providing shared parsing logic for PMS websites.

    Subclasses must define:
        - name: Spider identifier
        - pms_name: Human-readable PMS name
        - vendor: Company name
        - allowed_domains: List of domains to crawl
        - start_urls: Entry point URLs
    """

    # Subclasses override these
    pms_name = ""
    vendor = ""

    # Track visited URLs to avoid duplicates
    visited_urls = set()

    # CSS selectors that work across many marketing sites (overridable)
    SELECTORS = {
        "page_title": "h1::text",
        "page_description": "meta[name='description']::attr(content)",
        "section_headings": "h2::text, h3::text",
        "feature_lists": "ul li::text",
        "paragraphs": "p::text",
        "links": "a[href]::attr(href)",
    }

    custom_settings = {
        "DOWNLOAD_DELAY": 3,
        "RANDOMIZE_DOWNLOAD_DELAY": True,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 2,
    }

    def _now(self):
        return datetime.now(timezone.utc).isoformat()

    def _clean(self, text):
        """Clean extracted text: strip whitespace, collapse internal spaces."""
        if not text:
            return ""
        return re.sub(r"\s+", " ", text.strip())

    def _clean_list(self, items):
        """Clean a list of text items, removing empties."""
        return [self._clean(t) for t in items if self._clean(t)]

    def _extract_all_text(self, response):
        """Extract all visible text from the page body."""
        texts = response.css(
            "main ::text, article ::text, "
            "[role='main'] ::text, .content ::text, "
            "#content ::text, .page-content ::text"
        ).getall()
        if not texts:
            texts = response.css("body ::text").getall()
        return " ".join(self._clean(t) for t in texts if self._clean(t))

    def _categorize_module(self, text):
        """Infer module category from text content."""
        text_lower = text.lower()
        for category, keywords in MODULE_CATEGORY_KEYWORDS.items():
            if any(kw in text_lower for kw in keywords):
                return category
        return "other"

    def _extract_product_item(self, response):
        """Extract top-level product info from a main product page."""
        title = self._clean(
            response.css(self.SELECTORS["page_title"]).get("")
        )
        description = self._clean(
            response.css(self.SELECTORS["page_description"]).get("")
        )
        tagline = title

        # Try to get a better tagline from hero section
        hero_text = response.css(
            ".hero h1::text, .banner h1::text, "
            "[class*='hero'] h1::text, [class*='banner'] h1::text"
        ).get("")
        if hero_text:
            tagline = self._clean(hero_text)

        # Detect target segments
        all_text = self._extract_all_text(response).lower()
        segments = []
        segment_keywords = {
            "residential": ["residential", "apartment", "multifamily", "multi-family"],
            "commercial": ["commercial", "office", "retail", "industrial"],
            "mixed_use": ["mixed-use", "mixed use"],
            "affordable_housing": ["affordable", "section 8", "hud", "lihtc"],
            "student_housing": ["student housing", "student"],
            "senior_living": ["senior living", "senior housing", "assisted"],
            "hoa": ["hoa", "homeowner association", "community association", "condo"],
        }
        for segment, kws in segment_keywords.items():
            if any(kw in all_text for kw in kws):
                segments.append(segment)

        return PMSProductItem(
            pms_name=self.pms_name,
            vendor=self.vendor,
            url=response.url,
            tagline=tagline,
            description=description,
            target_segments=segments,
            scraped_at=self._now(),
        )

    def _extract_modules(self, response):
        """Extract feature modules from a features/product page."""
        items = []
        all_text = self._extract_all_text(response)

        # Strategy: each H2/H3 heading may represent a module/feature area
        sections = response.css("h2, h3")
        for section in sections:
            heading = self._clean(section.css("::text").get(""))
            if not heading or len(heading) < 3:
                continue

            # Gather text until next heading
            desc_parts = []
            features = []
            sibling = section
            for _ in range(20):  # limit traversal
                sibling = sibling.xpath("following-sibling::*[1]")
                if not sibling:
                    break
                tag = sibling.xpath("name()").get("")
                if tag in ("h2", "h3", "h1"):
                    break
                if tag == "ul":
                    features.extend(self._clean_list(sibling.css("li::text").getall()))
                elif tag == "p":
                    desc_parts.append(self._clean(sibling.css("::text").get("")))

            description = " ".join(desc_parts)
            category = self._categorize_module(heading + " " + description)

            if description or features:
                items.append(PMSModuleItem(
                    pms_name=self.pms_name,
                    module_name=heading,
                    category=category,
                    description=description,
                    features=features,
                    url=response.url,
                    scraped_at=self._now(),
                ))

        return items

    def _extract_domain_entities(self, response):
        """Infer domain entities from page text."""
        all_text = self._extract_all_text(response)
        text_lower = all_text.lower()
        items = []

        for entity_name, keywords in DOMAIN_ENTITY_KEYWORDS.items():
            matches = [kw for kw in keywords if kw in text_lower]
            if not matches:
                continue

            # Find a sentence that mentions this entity for context
            sentences = re.split(r"[.!?]+", all_text)
            context_sentences = [
                s.strip() for s in sentences
                if any(kw in s.lower() for kw in keywords)
            ]
            context = context_sentences[0][:300] if context_sentences else ""

            # Infer attributes from nearby text
            attributes = self._infer_attributes(entity_name, text_lower)

            # Infer relationships: other entities mentioned near this one
            relationships = []
            for other_entity, other_kws in DOMAIN_ENTITY_KEYWORDS.items():
                if other_entity == entity_name:
                    continue
                if any(kw in text_lower for kw in other_kws):
                    # Check proximity: both mentioned in same sentence
                    for sent in context_sentences[:5]:
                        sent_lower = sent.lower()
                        if any(kw in sent_lower for kw in other_kws):
                            relationships.append(other_entity)
                            break

            items.append(PMSDomainEntityItem(
                pms_name=self.pms_name,
                entity_name=entity_name,
                description=context,
                inferred_attributes=attributes,
                relationships=list(set(relationships)),
                source_context=context[:500],
                url=response.url,
                scraped_at=self._now(),
            ))

        return items

    def _infer_attributes(self, entity_name, text_lower):
        """Infer likely attributes for a domain entity based on context."""
        attribute_map = {
            "Property": ["name", "address", "type", "units", "status"],
            "Unit": ["number", "type", "bedrooms", "bathrooms", "sqft", "rent", "status"],
            "Lease": ["start_date", "end_date", "rent_amount", "security_deposit", "status", "type"],
            "Tenant": ["name", "email", "phone", "move_in_date", "balance"],
            "Owner": ["name", "email", "phone", "ownership_percentage"],
            "Charge": ["amount", "type", "date", "due_date", "status"],
            "Payment": ["amount", "date", "method", "reference", "status"],
            "Invoice": ["number", "amount", "date", "due_date", "status"],
            "Work Order": ["title", "description", "priority", "status", "assigned_to", "category"],
            "Vendor": ["name", "contact", "phone", "email", "category", "status"],
            "Inspection": ["date", "type", "status", "inspector", "notes"],
            "Applicant": ["name", "email", "phone", "status", "screening_result"],
            "Document": ["name", "type", "uploaded_date", "category"],
            "Account": ["number", "name", "type", "balance"],
            "Report": ["name", "type", "date_range", "format"],
            "Communication": ["type", "subject", "date", "recipient", "status"],
        }
        return attribute_map.get(entity_name, [])

    def _extract_integrations(self, response):
        """Extract integration/partner information from integration pages."""
        items = []
        all_text = self._extract_all_text(response)

        # Common integration partners in PMS space
        known_integrations = {
            "QuickBooks": "accounting",
            "Xero": "accounting",
            "Sage": "accounting",
            "Stripe": "payments",
            "PayLease": "payments",
            "RealPage": "payments",
            "TransUnion": "screening",
            "Experian": "screening",
            "Equifax": "screening",
            "RentPrep": "screening",
            "Zillow": "marketing",
            "Apartments.com": "marketing",
            "Realtor.com": "marketing",
            "Trulia": "marketing",
            "HotPads": "marketing",
            "DocuSign": "documents",
            "Adobe Sign": "documents",
            "Twilio": "communications",
            "SendGrid": "communications",
            "Mailchimp": "communications",
            "Google Workspace": "productivity",
            "Microsoft 365": "productivity",
            "Zapier": "automation",
            "Plaid": "banking",
        }

        for name, category in known_integrations.items():
            if name.lower() in all_text.lower():
                items.append(PMSIntegrationItem(
                    pms_name=self.pms_name,
                    integration_name=name,
                    category=category,
                    description=f"{name} integration detected from product page content.",
                    integration_type="native",
                    url=response.url,
                    scraped_at=self._now(),
                ))

        # Check for API/developer mentions
        api_keywords = ["rest api", "api access", "developer", "webhook", "sdk", "open api", "graphql"]
        if any(kw in all_text.lower() for kw in api_keywords):
            items.append(PMSIntegrationItem(
                pms_name=self.pms_name,
                integration_name="Public API",
                category="api",
                description="Platform exposes an API for third-party integrations.",
                integration_type="api",
                url=response.url,
                scraped_at=self._now(),
            ))

        return items

    def _extract_user_roles(self, response):
        """Extract user role information from page content."""
        all_text = self._extract_all_text(response)
        text_lower = all_text.lower()
        items = []

        for role_name, keywords in ROLE_KEYWORDS.items():
            matches = [kw for kw in keywords if kw in text_lower]
            if not matches:
                continue

            # Extract context
            sentences = re.split(r"[.!?]+", all_text)
            context_sentences = [
                s.strip() for s in sentences
                if any(kw in s.lower() for kw in keywords)
            ]
            description = context_sentences[0][:300] if context_sentences else ""

            items.append(PMSUserRoleItem(
                pms_name=self.pms_name,
                role_name=role_name,
                description=description,
                permissions=[],
                url=response.url,
                scraped_at=self._now(),
            ))

        return items

    def _extract_enterprise_features(self, response):
        """Extract enterprise-grade feature indicators."""
        all_text = self._extract_all_text(response)
        text_lower = all_text.lower()
        items = []

        for category, keywords in ENTERPRISE_KEYWORDS.items():
            matches = [kw for kw in keywords if kw in text_lower]
            if not matches:
                continue

            sentences = re.split(r"[.!?]+", all_text)
            context_sentences = [
                s.strip() for s in sentences
                if any(kw in s.lower() for kw in keywords)
            ]
            description = context_sentences[0][:300] if context_sentences else ""

            items.append(PMSEnterpriseFeatureItem(
                pms_name=self.pms_name,
                feature_name=matches[0].title(),
                category=category,
                description=description,
                url=response.url,
                scraped_at=self._now(),
            ))

        return items

    def _extract_workflows(self, response):
        """Extract workflow descriptions from page content."""
        all_text = self._extract_all_text(response)
        items = []

        workflow_patterns = [
            (r"(?:step\s*1|first)[^.]*\.\s*(?:step\s*2|then|next)[^.]*\.", "Sequential process"),
            (r"workflow[^.]*\.", "Described workflow"),
            (r"process[^.]*(?:automat|streamlin|simplif)[^.]*\.", "Automated process"),
        ]

        # Look for numbered/ordered content that suggests workflows
        ordered_lists = response.css("ol li::text").getall()
        if ordered_lists and len(ordered_lists) >= 2:
            steps = self._clean_list(ordered_lists)
            if steps:
                # Try to get the heading above this list
                heading = response.css("ol").xpath(
                    "preceding-sibling::h2[1]//text() | preceding-sibling::h3[1]//text()"
                ).get("")
                heading = self._clean(heading) or "Described Process"
                category = self._categorize_module(" ".join(steps))

                items.append(PMSWorkflowItem(
                    pms_name=self.pms_name,
                    workflow_name=heading,
                    category=category,
                    description=f"Multi-step process: {heading}",
                    steps=steps,
                    related_modules=[],
                    url=response.url,
                    scraped_at=self._now(),
                ))

        return items

    def parse_product_page(self, response):
        """Full extraction pipeline for a product/feature page."""
        if response.url in self.visited_urls:
            return
        self.visited_urls.add(response.url)

        self.logger.info(f"Parsing product page: {response.url}")

        # Extract all item types
        yield self._extract_product_item(response)

        for item in self._extract_modules(response):
            yield item

        for item in self._extract_domain_entities(response):
            yield item

        for item in self._extract_integrations(response):
            yield item

        for item in self._extract_user_roles(response):
            yield item

        for item in self._extract_enterprise_features(response):
            yield item

        for item in self._extract_workflows(response):
            yield item

    def should_follow_link(self, url):
        """Determine if a discovered link should be followed.
        Override in subclasses for platform-specific logic."""
        # Skip non-content pages
        skip_patterns = [
            r"/blog/", r"/news/", r"/press/", r"/careers/",
            r"/about-us", r"/contact", r"/privacy", r"/terms",
            r"/login", r"/signup", r"/register", r"/demo",
            r"/pricing", r"/support/ticket", r"/legal",
            r"\.(pdf|doc|docx|xls|xlsx|zip|png|jpg|gif|svg|css|js)$",
            r"#", r"mailto:", r"tel:", r"javascript:",
        ]
        url_lower = url.lower()
        return not any(re.search(pat, url_lower) for pat in skip_patterns)
