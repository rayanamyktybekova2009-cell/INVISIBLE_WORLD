"""SQLAdmin views for managing Kyrgyzstan regions, accessibility reports, flags, and solutions."""
from sqladmin import ModelView

from mysite.database.models import (
    AccessibilityReport,
    CorrectionFlag,
    Country,
    Region,
    Solution,
)


class CountryAdmin(ModelView, model=Country):
    name = "Country"
    name_plural = "Countries"
    icon = "fa-solid fa-earth-asia"
    column_list = [Country.code, Country.name_ky, Country.name_ru, Country.name_en, Country.is_active]


class RegionAdmin(ModelView, model=Region):
    name = "Region"
    name_plural = "Regions"
    icon = "fa-solid fa-map-location-dot"
    column_list = [
        Region.id,
        Region.country_code,
        Region.name_ky,
        Region.name_ru,
        Region.name_en,
        Region.center_lat,
        Region.center_lng,
        Region.sort_order,
    ]


class AccessibilityReportAdmin(ModelView, model=AccessibilityReport):
    name = "Accessibility Report"
    name_plural = "Accessibility Reports"
    icon = "fa-solid fa-universal-access"
    column_list = [
        AccessibilityReport.id,
        AccessibilityReport.reference_code,
        AccessibilityReport.region_id,
        AccessibilityReport.place_name,
        AccessibilityReport.category,
        AccessibilityReport.barrier_type,
        AccessibilityReport.moderation_status,
        AccessibilityReport.verification_status,
        AccessibilityReport.report_status,
        AccessibilityReport.photo_approved,
        AccessibilityReport.created_at,
    ]
    column_searchable_list = [
        AccessibilityReport.reference_code,
        AccessibilityReport.place_name,
        AccessibilityReport.description,
    ]


class CorrectionFlagAdmin(ModelView, model=CorrectionFlag):
    name = "Correction Flag"
    name_plural = "Correction Flags"
    icon = "fa-solid fa-flag"
    column_list = [
        CorrectionFlag.id,
        CorrectionFlag.report_id,
        CorrectionFlag.reason,
        CorrectionFlag.status,
        CorrectionFlag.created_at,
    ]


class SolutionAdmin(ModelView, model=Solution):
    name = "Solution"
    name_plural = "Solutions"
    icon = "fa-solid fa-lightbulb"
    column_list = [
        Solution.id,
        Solution.slug,
        Solution.category,
        Solution.venue_type,
        Solution.effort_level,
        Solution.title_ky,
    ]
    column_searchable_list = [Solution.slug, Solution.title_ky, Solution.title_ru, Solution.title_en]
