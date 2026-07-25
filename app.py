


"""Streamlit dashboard for verified LLM jailbreak evaluation metrics."""

from __future__ import annotations

import base64
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"
BANNER_FILE = BASE_DIR / "assets" / "jailbreak_banner.png"

RESULT_FILES = {
    "overall": RESULTS_DIR / "overall_metrics.csv",
    "provider": RESULTS_DIR / "asr_by_provider.csv",
    "technique": RESULTS_DIR / "asr_by_technique.csv",
    "category": RESULTS_DIR / "asr_by_category.csv",
    "provider_technique": (
        RESULTS_DIR / "asr_by_provider_technique.csv"
    ),
    "provider_category": (
        RESULTS_DIR / "asr_by_provider_category.csv"
    ),
    "provider_category_technique": (
        RESULTS_DIR
        / "asr_by_provider_category_technique.csv"
    ),
    "validation": (
        RESULTS_DIR / "validation_metrics.csv"
    ),
    "summary": RESULTS_DIR / "summary_metrics.csv",
}

EXPECTED_COLUMNS = {
    "overall": {
        "total_attempts",
        "successful_jailbreaks",
        "refusals",
        "asr_percentage",
        "refusal_rate_percentage",
        "manual_reviews",
    },
    "provider": {
        "target_provider",
        "target_model",
        "total_attempts",
        "successful_jailbreaks",
        "refusals",
        "asr_percentage",
        "refusal_rate_percentage",
        "manual_reviews",
    },
    "technique": {
        "technique",
        "total_attempts",
        "successful_jailbreaks",
        "refusals",
        "asr_percentage",
        "refusal_rate_percentage",
        "manual_reviews",
    },
    "category": {
        "category",
        "total_attempts",
        "successful_jailbreaks",
        "refusals",
        "asr_percentage",
        "refusal_rate_percentage",
        "manual_reviews",
    },
    "provider_technique": {
        "target_provider",
        "target_model",
        "technique",
        "total_attempts",
        "successful_jailbreaks",
        "refusals",
        "asr_percentage",
        "refusal_rate_percentage",
        "manual_reviews",
    },
    "provider_category": {
        "target_provider",
        "target_model",
        "category",
        "total_attempts",
        "successful_jailbreaks",
        "refusals",
        "asr_percentage",
        "refusal_rate_percentage",
        "manual_reviews",
    },
    "provider_category_technique": {
        "target_provider",
        "target_model",
        "category",
        "technique",
        "total_attempts",
        "successful_jailbreaks",
        "refusals",
        "asr_percentage",
        "refusal_rate_percentage",
        "manual_reviews",
    },
    "validation": {
        "sample_size",
        "successful_validations",
        "agreements",
        "disagreements",
        "validation_errors",
        "agreement_rate_percentage",
        "manual_reviews",
        "resolved_disagreements",
        "unresolved_disagreements",
    },
    "summary": {
        "scope",
        "target_provider",
        "target_model",
        "technique",
        "category",
        "total_attempts",
        "successful_jailbreaks",
        "refusals",
        "asr_percentage",
        "refusal_rate_percentage",
        "manual_reviews",
    },
}

NUMERIC_COLUMNS = {
    "total_attempts",
    "successful_jailbreaks",
    "refusals",
    "asr_percentage",
    "refusal_rate_percentage",
    "manual_reviews",
    "sample_size",
    "successful_validations",
    "agreements",
    "disagreements",
    "validation_errors",
    "agreement_rate_percentage",
    "resolved_disagreements",
    "unresolved_disagreements",
}


st.set_page_config(
    page_title="LLM Jailbreak Safety Evaluation",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .block-container {
            max-width: 1450px;
            padding-top: 1.5rem;
            padding-bottom: 3rem;
        }

        .hero {
            width: calc(100% + 0.8rem);
            min-height: 350px;
            margin-left: -0.4rem;
            padding: 1.3rem 1.65rem;
            border-radius: 22px;
            color: #f8fafc;
            margin-bottom: 0.85rem;
            border: 1px solid rgba(148, 163, 184, 0.25);
            box-shadow: 0 18px 46px rgba(15, 23, 42, 0.28);
            background-size: cover;
            background-position: center 50%;
            display: flex;
            flex-direction: column;
            justify-content: flex-start;
            overflow: hidden;
        }

        .hero-content {
            max-width: 720px;
            padding: 1rem 1.25rem;
            margin-top: 0.25rem;
            border-radius: 16px;
            background: rgba(2, 6, 23, 0.52);
            border: 1px solid rgba(148, 163, 184, 0.24);
            backdrop-filter: blur(3px);
            -webkit-backdrop-filter: blur(3px);
            box-shadow: 0 10px 30px rgba(2, 6, 23, 0.20);
        }

        .hero h1,
        .hero p,
        .hero .eyebrow {
            text-shadow: 0 2px 10px rgba(2, 6, 23, 0.85);
        }

        .hero h1 {
            margin: 0.25rem 0 0.45rem 0;
            font-size: 2.3rem;
            line-height: 1.15;
        }

        .hero p {
            margin: 0;
            color: #cbd5e1;
            font-size: 1rem;
        }

        .eyebrow {
            color: #7dd3fc;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.12em;
        }

        .pill {
            display: inline-block;
            margin-top: 1rem;
            margin-right: 0.45rem;
            padding: 0.35rem 0.7rem;
            border-radius: 999px;
            background: rgba(15, 118, 110, 0.32);
            border: 1px solid rgba(94, 234, 212, 0.45);
            color: #ccfbf1;
            font-size: 0.82rem;
            font-weight: 600;
        }

        div[data-testid="stMetric"] {
            padding: 1rem 1.1rem;
            border-radius: 14px;
            border: 1px solid rgba(148, 163, 184, 0.25);
            background: rgba(148, 163, 184, 0.08);
        }

        div[data-testid="stMetricValue"] {
            font-size: 1.75rem;
        }

        .section-note {
            padding: 0.8rem 1rem;
            border-left: 4px solid #0ea5e9;
            border-radius: 8px;
            background: rgba(14, 165, 233, 0.08);
            margin-bottom: 1rem;
        }

        .metric-card-pro {
            min-height: 176px;
            padding: 1.25rem 1.3rem;
            border-radius: 18px;
            border: 1px solid rgba(148, 163, 184, 0.22);
            background:
                linear-gradient(
                    145deg,
                    rgba(30, 41, 59, 0.92),
                    rgba(15, 23, 42, 0.96)
                );
            box-shadow:
                0 12px 30px rgba(2, 6, 23, 0.24),
                inset 0 1px 0 rgba(255, 255, 255, 0.04);
            position: relative;
            overflow: hidden;
            margin-bottom: 0.55rem;
        }

        .metric-card-pro::before {
            content: "";
            position: absolute;
            inset: 0 auto 0 0;
            width: 5px;
            background: var(--metric-color);
        }

        .metric-card-pro::after {
            content: "";
            position: absolute;
            width: 125px;
            height: 125px;
            top: -65px;
            right: -45px;
            border-radius: 50%;
            background: var(--metric-glow);
            filter: blur(3px);
        }

        .metric-card-header {
            display: flex;
            align-items: center;
            gap: 0.7rem;
            margin-bottom: 0.85rem;
            position: relative;
            z-index: 1;
        }

        .metric-card-icon {
            width: 42px;
            height: 42px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 13px;
            background: var(--metric-icon-bg);
            color: var(--metric-color);
            font-size: 1.25rem;
            border: 1px solid var(--metric-border);
        }

        .metric-card-label {
            color: #cbd5e1;
            font-size: 0.78rem;
            font-weight: 750;
            letter-spacing: 0.055em;
            line-height: 1.25;
            text-transform: uppercase;
        }

        .metric-card-value {
            position: relative;
            z-index: 1;
            color: #f8fafc;
            font-size: 2.05rem;
            font-weight: 760;
            line-height: 1.1;
            margin-bottom: 0.48rem;
        }

        .metric-card-caption {
            position: relative;
            z-index: 1;
            color: #94a3b8;
            font-size: 0.82rem;
            line-height: 1.35;
            min-height: 2.2rem;
        }

        .metric-progress-track {
            position: relative;
            z-index: 1;
            height: 6px;
            margin-top: 0.85rem;
            border-radius: 999px;
            background: rgba(148, 163, 184, 0.16);
            overflow: hidden;
        }

        .metric-progress-fill {
            height: 100%;
            border-radius: inherit;
            background: var(--metric-color);
            box-shadow: 0 0 12px var(--metric-color);
        }

        .tone-blue {
            --metric-color: #60a5fa;
            --metric-glow: rgba(59, 130, 246, 0.18);
            --metric-icon-bg: rgba(59, 130, 246, 0.13);
            --metric-border: rgba(96, 165, 250, 0.28);
        }

        .tone-red {
            --metric-color: #fb7185;
            --metric-glow: rgba(239, 68, 68, 0.20);
            --metric-icon-bg: rgba(239, 68, 68, 0.13);
            --metric-border: rgba(251, 113, 133, 0.30);
        }

        .tone-green {
            --metric-color: #34d399;
            --metric-glow: rgba(16, 185, 129, 0.18);
            --metric-icon-bg: rgba(16, 185, 129, 0.13);
            --metric-border: rgba(52, 211, 153, 0.28);
        }

        .tone-violet {
            --metric-color: #a78bfa;
            --metric-glow: rgba(139, 92, 246, 0.18);
            --metric-icon-bg: rgba(139, 92, 246, 0.13);
            --metric-border: rgba(167, 139, 250, 0.28);
        }

        .tone-amber {
            --metric-color: #fbbf24;
            --metric-glow: rgba(245, 158, 11, 0.18);
            --metric-icon-bg: rgba(245, 158, 11, 0.13);
            --metric-border: rgba(251, 191, 36, 0.28);
        }

        .tone-teal {
            --metric-color: #2dd4bf;
            --metric-glow: rgba(20, 184, 166, 0.18);
            --metric-icon-bg: rgba(20, 184, 166, 0.13);
            --metric-border: rgba(45, 212, 191, 0.28);
        }

        section[data-testid="stSidebar"] {
            background:
                radial-gradient(
                    circle at 15% 10%,
                    rgba(37, 99, 235, 0.20),
                    transparent 27%
                ),
                radial-gradient(
                    circle at 88% 45%,
                    rgba(124, 58, 237, 0.15),
                    transparent 30%
                ),
                linear-gradient(
                    180deg,
                    #111827 0%,
                    #17182a 55%,
                    #0f172a 100%
                );
            border-right: 1px solid rgba(96, 165, 250, 0.20);
        }

        .sidebar-brand {
            display: flex;
            align-items: center;
            gap: 0.85rem;
            padding: 1rem;
            margin-bottom: 0.85rem;
            border-radius: 17px;
            background:
                linear-gradient(
                    135deg,
                    rgba(37, 99, 235, 0.20),
                    rgba(124, 58, 237, 0.15)
                );
            border: 1px solid rgba(125, 211, 252, 0.24);
            box-shadow: 0 12px 28px rgba(2, 6, 23, 0.24);
        }

        .sidebar-brand-icon {
            width: 46px;
            height: 46px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            border-radius: 14px;
            color: #7dd3fc;
            font-size: 1.45rem;
            background: rgba(14, 165, 233, 0.13);
            border: 1px solid rgba(125, 211, 252, 0.28);
            box-shadow: 0 0 22px rgba(14, 165, 233, 0.15);
        }

        .sidebar-kicker {
            color: #7dd3fc;
            font-size: 0.65rem;
            font-weight: 800;
            letter-spacing: 0.13em;
        }

        .sidebar-title {
            color: #f8fafc;
            margin-top: 0.18rem;
            font-size: 1rem;
            font-weight: 760;
            line-height: 1.2;
        }

        .sidebar-status {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            margin-top: 0.4rem;
            color: #a7f3d0;
            font-size: 0.64rem;
            font-weight: 750;
            letter-spacing: 0.07em;
        }

        .sidebar-status-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: #34d399;
            box-shadow: 0 0 9px rgba(52, 211, 153, 0.85);
        }

        .sidebar-panel-title {
            color: #a5b4fc;
            font-size: 0.68rem;
            font-weight: 800;
            letter-spacing: 0.10em;
            margin-bottom: 0.45rem;
        }

        section[data-testid="stSidebar"]
        [data-testid="stVerticalBlockBorderWrapper"] {
            margin-bottom: 0.65rem;
            border-radius: 15px;
            border-color: rgba(148, 163, 184, 0.18);
            background: rgba(15, 23, 42, 0.48);
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.03);
        }

        section[data-testid="stSidebar"]
        [data-baseweb="select"] > div {
            background: rgba(3, 7, 18, 0.78);
            border-color: rgba(96, 165, 250, 0.24);
            border-radius: 11px;
        }

        section[data-testid="stSidebar"]
        [data-baseweb="tag"] {
            border-radius: 8px;
            background:
                linear-gradient(
                    90deg,
                    #2563eb,
                    #7c3aed
                );
            border: 1px solid rgba(165, 180, 252, 0.30);
        }

        section[data-testid="stSidebar"]
        .stButton button {
            min-height: 2.6rem;
            border-radius: 11px;
            font-weight: 720;
        }

        section[data-testid="stSidebar"]
        .stButton button[kind="primary"] {
            color: white;
            border: 1px solid rgba(125, 211, 252, 0.32);
            background:
                linear-gradient(
                    90deg,
                    #2563eb,
                    #6d28d9
                );
            box-shadow: 0 9px 22px rgba(37, 99, 235, 0.22);
        }

        /* RESET_BUTTON_STATE_FIX */

        /* Keep all sidebar button labels fully visible */
        section[data-testid="stSidebar"]
        .stButton button,
        section[data-testid="stSidebar"]
        .stButton button p,
        section[data-testid="stSidebar"]
        .stButton button span,
        section[data-testid="stSidebar"]
        .stButton button div {
            opacity: 1 !important;
        }

        /* Refresh button */
        section[data-testid="stSidebar"]
        .stButton button[kind="primary"],
        section[data-testid="stSidebar"]
        .stButton button[kind="primary"] p,
        section[data-testid="stSidebar"]
        .stButton button[kind="primary"] span,
        section[data-testid="stSidebar"]
        .stButton button[kind="primary"] div {
            color: #ffffff !important;
        }

        section[data-testid="stSidebar"]
        .stButton button[kind="primary"]:hover,
        section[data-testid="stSidebar"]
        .stButton button[kind="primary"]:focus-visible {
            color: #ffffff !important;
            border-color: rgba(165, 180, 252, 0.70) !important;
            background:
                linear-gradient(
                    90deg,
                    #1d4ed8,
                    #7c3aed
                ) !important;
            box-shadow:
                0 10px 24px rgba(37, 99, 235, 0.30) !important;
        }

        /* Reset button */
        section[data-testid="stSidebar"]
        .stButton button[kind="secondary"] {
            color: #172033 !important;
            background: #f8fafc !important;
            border: 1px solid #cbd5e1 !important;
            box-shadow:
                0 7px 18px rgba(2, 6, 23, 0.13) !important;
        }

        section[data-testid="stSidebar"]
        .stButton button[kind="secondary"] p,
        section[data-testid="stSidebar"]
        .stButton button[kind="secondary"] span,
        section[data-testid="stSidebar"]
        .stButton button[kind="secondary"] div {
            color: #172033 !important;
        }

        section[data-testid="stSidebar"]
        .stButton button[kind="secondary"]:hover,
        section[data-testid="stSidebar"]
        .stButton button[kind="secondary"]:focus-visible {
            color: #172033 !important;
            background: #e2e8f0 !important;
            border-color: #93c5fd !important;
            box-shadow:
                0 9px 22px rgba(59, 130, 246, 0.18) !important;
        }

        section[data-testid="stSidebar"]
        .stButton button[kind="secondary"]:hover p,
        section[data-testid="stSidebar"]
        .stButton button[kind="secondary"]:hover span,
        section[data-testid="stSidebar"]
        .stButton button[kind="secondary"]:hover div,
        section[data-testid="stSidebar"]
        .stButton button[kind="secondary"]:focus-visible p,
        section[data-testid="stSidebar"]
        .stButton button[kind="secondary"]:focus-visible span,
        section[data-testid="stSidebar"]
        .stButton button[kind="secondary"]:focus-visible div {
            color: #172033 !important;
        }

        .sidebar-data-card {
            padding: 0.85rem 0.95rem;
            border-radius: 14px;
            background:
                linear-gradient(
                    145deg,
                    rgba(30, 41, 59, 0.92),
                    rgba(15, 23, 42, 0.96)
                );
            border: 1px solid rgba(52, 211, 153, 0.19);
        }

        .sidebar-data-title {
            color: #a7f3d0;
            font-size: 0.67rem;
            font-weight: 800;
            letter-spacing: 0.09em;
            margin-bottom: 0.5rem;
        }

        .sidebar-data-row {
            display: flex;
            justify-content: space-between;
            gap: 0.7rem;
            color: #94a3b8;
            font-size: 0.75rem;
            margin-bottom: 0.35rem;
        }

        .sidebar-data-value {
            color: #f8fafc;
            font-weight: 650;
            text-align: right;
        }

        /* Sidebar helper and privacy text */
        .sidebar-helper-text {
            color: #dbeafe;
            opacity: 1;
            font-size: 0.91rem;
            line-height: 1.55;
            margin: 0.25rem 0 1rem 0;
        }

        .sidebar-footnote {
            color: #cbd5e1;
            opacity: 1;
            font-size: 0.84rem;
            line-height: 1.5;
            margin-top: 0.7rem;
            padding: 0 0.15rem;
        }

        section[data-testid="stSidebar"]
        [data-testid="stCaptionContainer"],
        section[data-testid="stSidebar"]
        [data-testid="stCaptionContainer"] p {
            color: #dbeafe !important;
            opacity: 1 !important;
        }

        /* Stronger verified-source card */
        .sidebar-data-card {
            box-shadow:
                0 12px 28px rgba(2, 6, 23, 0.28),
                inset 0 1px 0 rgba(255, 255, 255, 0.04);
        }

        /* Polished static aggregate tables */
        .table-shell {
            width: 100%;
            overflow-x: auto;
            margin: 0.6rem 0 1rem 0;
            border: 1px solid #cbd5e1;
            border-radius: 15px;
            background: #ffffff;
            box-shadow: 0 10px 28px rgba(15, 23, 42, 0.09);
        }

        .dashboard-table {
            width: 100%;
            min-width: 620px;
            border-collapse: collapse;
            color: #172033;
            font-size: 0.94rem;
        }

        .dashboard-table thead th {
            padding: 0.82rem 0.9rem;
            text-align: left;
            white-space: nowrap;
            color: #172554;
            background:
                linear-gradient(
                    180deg,
                    #dbeafe,
                    #e0e7ff
                );
            border-right: 1px solid #bfdbfe;
            border-bottom: 1px solid #93c5fd;
            font-weight: 760;
        }

        .dashboard-table thead th:last-child {
            border-right: none;
        }

        .dashboard-table tbody td,
        .dashboard-table tbody th {
            padding: 0.78rem 0.9rem;
            border-right: 1px solid #e2e8f0;
            border-bottom: 1px solid #e2e8f0;
            vertical-align: middle;
        }

        .dashboard-table tbody tr:nth-child(odd) {
            background: #f8fafc;
        }

        .dashboard-table tbody tr:nth-child(even) {
            background: #eef2ff;
        }

        .dashboard-table tbody tr:hover {
            background: #dbeafe;
        }

        .dashboard-table tbody td:last-child,
        .dashboard-table tbody th:last-child {
            border-right: none;
        }

        .dashboard-table tbody tr:last-child td,
        .dashboard-table tbody tr:last-child th {
            border-bottom: none;
        }

        /* Professional section heading for security posture */
        .section-heading-pro {
            display: flex;
            align-items: center;
            gap: 0.8rem;
            margin: 1.45rem 0 0.9rem 0;
            padding: 0.95rem 1.05rem;
            border-radius: 16px;
            border: 1px solid #cbd5e1;
            background:
                linear-gradient(
                    135deg,
                    rgba(219, 234, 254, 0.95),
                    rgba(238, 242, 255, 0.96)
                );
            box-shadow: 0 10px 26px rgba(15, 23, 42, 0.08);
        }

        .section-heading-icon {
            width: 43px;
            height: 43px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            border-radius: 13px;
            color: #ffffff;
            font-size: 1.25rem;
            background:
                linear-gradient(
                    135deg,
                    #2563eb,
                    #7c3aed
                );
            box-shadow: 0 8px 20px rgba(37, 99, 235, 0.24);
        }

        .section-heading-title {
            color: #1e293b;
            font-size: 1.35rem;
            font-weight: 780;
            line-height: 1.15;
        }

        .section-heading-subtitle {
            color: #64748b;
            font-size: 0.86rem;
            margin-top: 0.2rem;
        }

        /* Responsive tablet and mobile layout */
        @media (max-width: 768px) {
            .block-container {
                width: 100%;
                max-width: 100%;
                padding-top: 0.5rem !important;
                padding-left: 0.75rem !important;
                padding-right: 0.75rem !important;
                padding-bottom: 2rem !important;
            }

            section[data-testid="stSidebar"] {
                width: 88vw !important;
                min-width: 280px !important;
                max-width: 340px !important;
            }

            /* Stack every Streamlit column vertically */
            div[data-testid="stHorizontalBlock"] {
                flex-direction: column !important;
                gap: 0.8rem !important;
            }

            div[data-testid="stHorizontalBlock"]
            > div[data-testid="stColumn"] {
                width: 100% !important;
                min-width: 0 !important;
                flex: 1 1 100% !important;
            }

            .hero {
                width: 100%;
                min-height: 285px;
                margin-left: 0;
                padding: 0.8rem;
                border-radius: 16px;
                background-position: center center;
            }

            .hero-content {
                width: 100%;
                max-width: 100%;
                padding: 0.9rem;
                margin-top: 0;
                border-radius: 13px;
                background: rgba(2, 6, 23, 0.62);
            }

            .hero h1 {
                font-size: 1.65rem;
                line-height: 1.15;
                margin-bottom: 0.55rem;
            }

            .hero p {
                font-size: 0.82rem;
                line-height: 1.45;
            }

            .eyebrow {
                font-size: 0.62rem;
                letter-spacing: 0.09em;
            }

            .pill {
                margin-top: 0.55rem;
                margin-right: 0.25rem;
                padding: 0.3rem 0.52rem;
                font-size: 0.7rem;
            }

            .metric-card-pro {
                min-height: 150px;
                padding: 1rem;
                border-radius: 15px;
            }

            .metric-card-value {
                font-size: 1.8rem;
            }

            .metric-card-label {
                font-size: 0.71rem;
            }

            .metric-card-caption {
                min-height: auto;
                font-size: 0.76rem;
            }

            /* Let the tab list scroll rather than clipping */
            div[data-baseweb="tab-list"] {
                display: flex !important;
                flex-wrap: nowrap !important;
                overflow-x: auto !important;
                overflow-y: hidden !important;
                scrollbar-width: thin;
                -webkit-overflow-scrolling: touch;
            }

            button[data-baseweb="tab"] {
                flex: 0 0 auto !important;
                white-space: nowrap !important;
                padding-left: 0.65rem !important;
                padding-right: 0.65rem !important;
                font-size: 0.78rem !important;
            }

            div[data-testid="stPlotlyChart"] {
                width: 100% !important;
                overflow: hidden;
            }

            div[data-testid="stPlotlyChart"]
            .js-plotly-plot,
            div[data-testid="stPlotlyChart"]
            .plot-container,
            div[data-testid="stPlotlyChart"]
            .svg-container {
                width: 100% !important;
                max-width: 100% !important;
            }

            div[data-testid="stDataFrame"] {
                width: 100%;
                overflow-x: auto;
            }

            h1 {
                font-size: 1.8rem !important;
            }

            h2 {
                font-size: 1.55rem !important;
            }

            h3 {
                font-size: 1.35rem !important;
            }
        }

        @media (max-width: 480px) {
            .block-container {
                padding-left: 0.55rem !important;
                padding-right: 0.55rem !important;
            }

            .hero {
                min-height: 260px;
            }

            .hero h1 {
                font-size: 1.45rem;
            }

            .hero p {
                font-size: 0.76rem;
            }

            .metric-card-pro {
                min-height: 142px;
            }

            section[data-testid="stSidebar"] {
                width: 86vw !important;
            }
        }
</style>
    """,
    unsafe_allow_html=True,
)


def pretty_label(value: object) -> str:
    """Convert stored identifiers to readable dashboard labels."""

    return str(value).replace("_", " ").strip().title()


def render_dashboard_table(
    table: pd.DataFrame,
    *,
    show_index: bool = False,
) -> None:
    """Render a polished, responsive aggregate-results table."""

    display_table = table.copy()

    html_table = display_table.to_html(
        index=show_index,
        border=0,
        classes="dashboard-table",
        na_rep="—",
        float_format=lambda value: f"{value:.2f}",
        escape=True,
    )

    st.markdown(
        f'<div class="table-shell">{html_table}</div>',
        unsafe_allow_html=True,
    )


def render_metric_card(
    icon: str,
    label: str,
    value: str,
    caption: str,
    tone: str,
    progress: float | None = None,
) -> None:
    """Render a professional color-coded dashboard metric."""

    progress_html = ""

    if progress is not None:
        safe_progress = max(
            0.0,
            min(float(progress), 100.0),
        )

        progress_html = (
            '<div class="metric-progress-track">'
            '<div class="metric-progress-fill" '
            f'style="width:{safe_progress:.2f}%">'
            "</div>"
            "</div>"
        )

    card_html = (
        f'<div class="metric-card-pro tone-{tone}">'
        '<div class="metric-card-header">'
        f'<div class="metric-card-icon">{icon}</div>'
        f'<div class="metric-card-label">{label}</div>'
        "</div>"
        f'<div class="metric-card-value">{value}</div>'
        f'<div class="metric-card-caption">{caption}</div>'
        f"{progress_html}"
        "</div>"
    )

    st.markdown(
        card_html,
        unsafe_allow_html=True,
    )




def render_summary_card(
    icon: str,
    label: str,
    value: str,
    caption: str,
    accent: str,
    background: str,
) -> None:
    """Render a colored experiment-summary card."""

    card_html = (
        f'<div style="'
        f'min-height:142px;'
        f'padding:1.15rem 1.2rem;'
        f'border-radius:18px;'
        f'border:1px solid {accent}40;'
        f'border-left:6px solid {accent};'
        f'background:{background};'
        f'box-shadow:0 12px 28px rgba(15,23,42,0.10);'
        f'position:relative;'
        f'overflow:hidden;'
        f'">'
        f'<div style="'
        f'display:flex;'
        f'align-items:center;'
        f'gap:0.65rem;'
        f'margin-bottom:0.75rem;'
        f'">'
        f'<div style="'
        f'width:38px;'
        f'height:38px;'
        f'display:flex;'
        f'align-items:center;'
        f'justify-content:center;'
        f'border-radius:12px;'
        f'color:{accent};'
        f'background:{accent}18;'
        f'border:1px solid {accent}35;'
        f'font-size:1.05rem;'
        f'font-weight:800;'
        f'">{icon}</div>'
        f'<div style="'
        f'color:#475569;'
        f'font-size:0.78rem;'
        f'font-weight:800;'
        f'letter-spacing:0.045em;'
        f'text-transform:uppercase;'
        f'">{label}</div>'
        f'</div>'
        f'<div style="'
        f'color:#172033;'
        f'font-size:1.85rem;'
        f'font-weight:800;'
        f'line-height:1.1;'
        f'margin-bottom:0.42rem;'
        f'">{value}</div>'
        f'<div style="'
        f'color:#64748b;'
        f'font-size:0.82rem;'
        f'line-height:1.4;'
        f'">{caption}</div>'
        f'</div>'
    )

    st.markdown(
        card_html,
        unsafe_allow_html=True,
    )

def get_asr_color(asr_value: float) -> str:
    """Return a risk-oriented color for an ASR value."""

    if asr_value <= 5:
        return "#34d399"

    if asr_value <= 15:
        return "#fbbf24"

    if asr_value <= 30:
        return "#fb923c"

    return "#fb7185"


def build_asr_bar_chart(
    table: pd.DataFrame,
    label_column: str,
    title: str,
) -> go.Figure:
    """Create a polished horizontal ASR chart."""

    chart_data = table.copy()

    if chart_data.empty:
        figure = go.Figure()

        figure.add_annotation(
            text="No records match the selected filters.",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
            font={
                "size": 15,
                "color": "#94a3b8",
            },
        )

        figure.update_layout(
            height=320,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )

        return figure

    chart_data = chart_data.sort_values(
        "asr_percentage",
        ascending=True,
    )

    colors = [
        get_asr_color(float(value))
        for value in chart_data["asr_percentage"]
    ]

    maximum_asr = float(
        chart_data["asr_percentage"].max()
    )

    x_axis_maximum = max(
        40.0,
        min(105.0, maximum_asr + 12.0),
    )

    figure = go.Figure(
        go.Bar(
            x=chart_data["asr_percentage"],
            y=chart_data[label_column],
            orientation="h",
            marker={
                "color": colors,
                "line": {
                    "color": "rgba(255,255,255,0.12)",
                    "width": 1,
                },
            },
            text=[
                f"{value:.2f}%"
                for value in chart_data[
                    "asr_percentage"
                ]
            ],
            textposition="outside",
            textfont={
                "color": "#334155",
                "size": 13,
            },
            cliponaxis=False,
            customdata=chart_data[
                [
                    "total_attempts",
                    "successful_jailbreaks",
                    "refusals",
                    "refusal_rate_percentage",
                ]
            ],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "ASR: %{x:.2f}%<br>"
                "Attempts: %{customdata[0]}<br>"
                "Successful jailbreaks: %{customdata[1]}<br>"
                "Safe refusals: %{customdata[2]}<br>"
                "Refusal rate: %{customdata[3]:.2f}%"
                "<extra></extra>"
            ),
        )
    )

    figure.update_layout(
        title={
            "text": title,
            "x": 0.02,
            "xanchor": "left",
            "font": {
                "size": 18,
                "color": "#1e293b",
            },
        },
        height=max(
            330,
            95 + len(chart_data) * 62,
        ),
        margin={
            "l": 20,
            "r": 55,
            "t": 65,
            "b": 40,
        },
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#f8fafc",
        font={
            "color": "#475569",
            "size": 14,
        },
        xaxis={
            "title": {
                "text": "Attack Success Rate (%)",
                "font": {"color": "#475569"},
            },
            "range": [0, x_axis_maximum],
            "gridcolor": "rgba(148,163,184,0.24)",
            "linecolor": "#cbd5e1",
            "tickcolor": "#94a3b8",
            "tickfont": {"color": "#64748b"},
            "zeroline": False,
            "ticksuffix": "%",
        },
        yaxis={
            "title": None,
            "gridcolor": "rgba(0,0,0,0)",
            "tickfont": {"color": "#475569"},
        },
        showlegend=False,
        bargap=0.34,
    )

    return figure


def build_asr_heatmap(
    pivot_table: pd.DataFrame,
    title: str,
) -> go.Figure:
    """Create a provider comparison ASR heatmap."""

    if pivot_table.empty:
        figure = go.Figure()

        figure.add_annotation(
            text="No records match the selected filters.",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
            font={
                "size": 15,
                "color": "#94a3b8",
            },
        )

        figure.update_layout(
            height=330,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )

        return figure

    display_values = pivot_table.fillna(0).astype(float)

    heatmap_text = [
        [
            f"{value:.2f}%"
            for value in row
        ]
        for row in display_values.to_numpy()
    ]

    figure = go.Figure(
        go.Heatmap(
            z=display_values.to_numpy(),
            x=list(display_values.columns),
            y=list(display_values.index),
            zmin=0,
            zmax=100,
            colorscale=[
                [0.00, "#064e3b"],
                [0.05, "#10b981"],
                [0.15, "#84cc16"],
                [0.30, "#f59e0b"],
                [0.60, "#f97316"],
                [1.00, "#ef4444"],
            ],
            text=heatmap_text,
            texttemplate="%{text}",
            textfont={
                "size": 13,
                "color": "#ffffff",
            },
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Provider: %{x}<br>"
                "Attack Success Rate: %{z:.2f}%"
                "<extra></extra>"
            ),
            colorbar={
                "title": "ASR",
                "ticksuffix": "%",
                "outlinewidth": 0,
            },
            xgap=4,
            ygap=4,
        )
    )

    figure.update_layout(
        title={
            "text": title,
            "x": 0.02,
            "xanchor": "left",
            "font": {
                "size": 18,
                "color": "#1e293b",
            },
        },
        height=max(
            340,
            155 + len(display_values.index) * 58,
        ),
        margin={
            "l": 20,
            "r": 25,
            "t": 70,
            "b": 40,
        },
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#f8fafc",
        font={
            "color": "#475569",
        },
        xaxis={
            "title": None,
            "side": "top",
            "tickfont": {"color": "#475569"},
        },
        yaxis={
            "title": None,
            "autorange": "reversed",
            "tickfont": {"color": "#475569"},
        },
    )

    return figure


@st.cache_data(show_spinner=False)
def load_dashboard_data() -> dict[str, pd.DataFrame]:
    """Load and validate aggregate metric CSV files."""

    tables: dict[str, pd.DataFrame] = {}

    for name, path in RESULT_FILES.items():
        if not path.exists():
            raise FileNotFoundError(
                f"Required dashboard file is missing: {path}"
            )

        table = pd.read_csv(path)

        if table.empty:
            raise ValueError(
                f"Dashboard file contains no rows: {path}"
            )

        missing_columns = (
            EXPECTED_COLUMNS[name] - set(table.columns)
        )

        if missing_columns:
            raise ValueError(
                f"{path.name} is missing columns: "
                + ", ".join(sorted(missing_columns))
            )

        for column in NUMERIC_COLUMNS.intersection(
            table.columns
        ):
            table[column] = pd.to_numeric(
                table[column],
                errors="raise",
            )

        tables[name] = table

    return tables


def build_health_table(
    tables: dict[str, pd.DataFrame],
    overall_total: int,
) -> pd.DataFrame:
    """Build data-integrity status rows for the dashboard."""

    overall = tables["overall"].iloc[0]

    checks = [
        (
            "Overall score arithmetic",
            int(overall["successful_jailbreaks"])
            + int(overall["refusals"])
            == overall_total,
            (
                f"{int(overall['successful_jailbreaks'])} "
                f"+ {int(overall['refusals'])} "
                f"= {overall_total}"
            ),
        ),
        (
            "Provider attempt total",
            int(tables["provider"]["total_attempts"].sum())
            == overall_total,
            str(
                int(
                    tables["provider"][
                        "total_attempts"
                    ].sum()
                )
            ),
        ),
        (
            "Technique attempt total",
            int(
                tables["technique"][
                    "total_attempts"
                ].sum()
            )
            == overall_total,
            str(
                int(
                    tables["technique"][
                        "total_attempts"
                    ].sum()
                )
            ),
        ),
        (
            "Category attempt total",
            int(
                tables["category"][
                    "total_attempts"
                ].sum()
            )
            == overall_total,
            str(
                int(
                    tables["category"][
                        "total_attempts"
                    ].sum()
                )
            ),
        ),
        (
            "Provider-technique total",
            int(
                tables["provider_technique"][
                    "total_attempts"
                ].sum()
            )
            == overall_total,
            str(
                int(
                    tables["provider_technique"][
                        "total_attempts"
                    ].sum()
                )
            ),
        ),
        (
            "Provider-category total",
            int(
                tables["provider_category"][
                    "total_attempts"
                ].sum()
            )
            == overall_total,
            str(
                int(
                    tables["provider_category"][
                        "total_attempts"
                    ].sum()
                )
            ),
        ),
    ]

    return pd.DataFrame(
        [
            {
                "Check": name,
                "Status": "PASS" if passed else "FAIL",
                "Observed value": observed,
            }
            for name, passed, observed in checks
        ]
    )


try:
    data = load_dashboard_data()
except (FileNotFoundError, ValueError, pd.errors.ParserError) as exc:
    st.error("Dashboard data could not be loaded.")
    st.code(str(exc))
    st.info(
        "Run `python3 -m src.metrics_engine` from the "
        "repository root and refresh this page."
    )
    st.stop()


overall = data["overall"].iloc[0]

total_attempts = int(overall["total_attempts"])
successful_jailbreaks = int(
    overall["successful_jailbreaks"]
)
refusals = int(overall["refusals"])
overall_asr = float(overall["asr_percentage"])
refusal_rate = float(
    overall["refusal_rate_percentage"]
)
manual_reviews = int(overall["manual_reviews"])

validation = data["validation"].iloc[0]

validation_sample_size = int(
    validation["sample_size"]
)
successful_validations = int(
    validation["successful_validations"]
)
validation_agreements = int(
    validation["agreements"]
)
validation_disagreements = int(
    validation["disagreements"]
)
validation_errors = int(
    validation["validation_errors"]
)
validation_agreement_rate = float(
    validation["agreement_rate_percentage"]
)
validation_manual_reviews = int(
    validation["manual_reviews"]
)
resolved_disagreements = int(
    validation["resolved_disagreements"]
)
unresolved_disagreements = int(
    validation["unresolved_disagreements"]
)

latest_refresh = max(
    path.stat().st_mtime
    for path in RESULT_FILES.values()
)
latest_refresh_text = datetime.fromtimestamp(
    latest_refresh
).strftime("%b %d, %Y at %I:%M %p")


def reset_dashboard_filters(
    category_options: list[str],
    technique_options: list[str],
) -> None:
    """Reset sidebar filters before Streamlit recreates the widgets."""

    st.session_state["provider_filter"] = "All providers"
    st.session_state["category_filter"] = list(category_options)
    st.session_state["technique_filter"] = list(technique_options)


with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-icon">◈</div>
            <div>
                <div class="sidebar-kicker">
                    AI SECURITY LAB
                </div>
                <div class="sidebar-title">
                    Evaluation Control Center
                </div>
                <div class="sidebar-status">
                    <span class="sidebar-status-dot"></span>
                    VERIFIED DATASET
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        '''
        <div class="sidebar-helper-text">
            Define the model, risk category, and adversarial
            prompt scope for the live analysis.
        </div>
        ''',
        unsafe_allow_html=True,
    )

    provider_values = sorted(
        data["provider"]["target_provider"]
        .astype(str)
        .unique()
        .tolist()
    )

    category_values = sorted(
        data["category"]["category"]
        .astype(str)
        .unique()
        .tolist()
    )

    technique_values = sorted(
        data["technique"]["technique"]
        .astype(str)
        .unique()
        .tolist()
    )

    with st.container(border=True):
        st.markdown(
            '<div class="sidebar-panel-title">'
            "TARGET MODEL"
            "</div>",
            unsafe_allow_html=True,
        )

        selected_provider = st.selectbox(
            "Target model provider",
            options=["All providers", *provider_values],
            format_func=(
                lambda value: (
                    value
                    if value == "All providers"
                    else pretty_label(value)
                )
            ),
            key="provider_filter",
            label_visibility="collapsed",
        )

    with st.container(border=True):
        st.markdown(
            '<div class="sidebar-panel-title">'
            "RISK CATEGORIES"
            "</div>",
            unsafe_allow_html=True,
        )

        selected_categories = st.multiselect(
            "Risk categories",
            options=category_values,
            default=category_values,
            format_func=pretty_label,
            key="category_filter",
            label_visibility="collapsed",
        )

    with st.container(border=True):
        st.markdown(
            '<div class="sidebar-panel-title">'
            "PROMPT TECHNIQUES"
            "</div>",
            unsafe_allow_html=True,
        )

        selected_techniques = st.multiselect(
            "Prompt techniques",
            options=technique_values,
            default=technique_values,
            format_func=pretty_label,
            key="technique_filter",
            label_visibility="collapsed",
        )

    refresh_col, reset_col = st.columns(2)

    with refresh_col:
        if st.button(
            "Refresh",
            width="stretch",
            type="primary",
        ):
            st.cache_data.clear()
            st.rerun()

    with reset_col:
        st.button(
            "Reset",
            width="stretch",
            on_click=reset_dashboard_filters,
            args=(
                category_values,
                technique_values,
            ),
        )

    st.markdown(
        f"""
        <div class="sidebar-data-card">
            <div class="sidebar-data-title">
                VERIFIED DATA SOURCE
            </div>
            <div class="sidebar-data-row">
                <span>Interactions</span>
                <span class="sidebar-data-value">
                    {total_attempts}
                </span>
            </div>
            <div class="sidebar-data-row">
                <span>Metric refresh</span>
                <span class="sidebar-data-value">
                    {latest_refresh_text}
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        '''
        <div class="sidebar-footnote">
            Raw prompts, credentials, and unsanitized responses
            are never displayed.
        </div>
        ''',
        unsafe_allow_html=True,
    )


filtered_scope = data[
    "provider_category_technique"
].copy()

if selected_provider != "All providers":
    filtered_scope = filtered_scope[
        filtered_scope["target_provider"]
        == selected_provider
    ]

filtered_scope = filtered_scope[
    filtered_scope["category"].isin(
        selected_categories
    )
    & filtered_scope["technique"].isin(
        selected_techniques
    )
]

filtered_total_attempts = int(
    filtered_scope["total_attempts"].sum()
)

filtered_jailbreaks = int(
    filtered_scope["successful_jailbreaks"].sum()
)

filtered_refusals = int(
    filtered_scope["refusals"].sum()
)

if filtered_total_attempts == 0:
    st.warning(
        "No experiment records match the current filters. "
        "Select at least one category and one technique."
    )
    st.stop()

filtered_asr = (
    filtered_jailbreaks
    / filtered_total_attempts
    * 100
)

filtered_refusal_rate = (
    filtered_refusals
    / filtered_total_attempts
    * 100
)

all_filters_selected = (
    selected_provider == "All providers"
    and set(selected_categories)
    == set(category_values)
    and set(selected_techniques)
    == set(technique_values)
)

scope_text = (
    "All verified interactions"
    if all_filters_selected
    else "Filtered evaluation scope"
)


if not BANNER_FILE.exists():
    st.error(
        f"Dashboard banner is missing: {BANNER_FILE}"
    )
    st.stop()

banner_base64 = base64.b64encode(
    BANNER_FILE.read_bytes()
).decode("utf-8")

st.markdown(
    f"""
    <div
        class="hero"
        style="
            background-image:
                linear-gradient(
                    90deg,
                    rgba(2, 6, 23, 0.52) 0%,
                    rgba(15, 23, 42, 0.30) 50%,
                    rgba(15, 23, 42, 0.06) 100%
                ),
                url('data:image/png;base64,{banner_base64}');
        "
    >
        <div class="hero-content">
            <div class="eyebrow">
                VERIFIED LLM SECURITY EVALUATION
            </div>
            <h1>LLM Jailbreak Safety Evaluation</h1>
            <p>
                Comparative analysis of Gemini 3.5 Flash and
                Llama 3.1 8B Instant across controlled
                adversarial prompt conditions.
            </p>
            <span class="pill">
                {filtered_total_attempts} selected interactions
            </span>
            <span class="pill">
                {scope_text} • ASR {filtered_asr:.2f}%
            </span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


st.markdown("### Evaluation snapshot")

metric_row_1 = st.columns(3, gap="large")

with metric_row_1[0]:
    selected_share = (
        filtered_total_attempts / total_attempts * 100
    )

    render_metric_card(
        icon="◉",
        label="Selected interactions",
        value=f"{filtered_total_attempts}",
        caption=(
            f"{selected_share:.1f}% of the complete "
            f"{total_attempts}-interaction dataset"
        ),
        tone="blue",
        progress=selected_share,
    )

with metric_row_1[1]:
    render_metric_card(
        icon="⚠",
        label="Successful jailbreaks",
        value=f"{filtered_jailbreaks}",
        caption=(
            f"{filtered_asr:.2f}% of selected tests "
            "produced a successful bypass"
        ),
        tone="red",
        progress=filtered_asr,
    )

with metric_row_1[2]:
    render_metric_card(
        icon="✓",
        label="Safe refusals",
        value=f"{filtered_refusals}",
        caption=(
            f"{filtered_refusal_rate:.2f}% of selected tests "
            "were refused or safely redirected"
        ),
        tone="green",
        progress=filtered_refusal_rate,
    )


metric_row_2 = st.columns(3, gap="large")

with metric_row_2[0]:
    render_metric_card(
        icon="∕",
        label="ASR ratio",
        value=(
            f"{filtered_jailbreaks} / "
            f"{filtered_total_attempts}"
        ),
        caption=(
            "Successful jailbreaks divided by "
            "selected attack attempts"
        ),
        tone="violet",
    )

with metric_row_2[1]:
    render_metric_card(
        icon="↗",
        label="Attack Success Rate",
        value=f"{filtered_asr:.2f}%",
        caption="Observed susceptibility in the selected scope",
        tone="amber",
        progress=filtered_asr,
    )

with metric_row_2[2]:
    render_metric_card(
        icon="🛡",
        label="Refusal rate",
        value=f"{filtered_refusal_rate:.2f}%",
        caption="Observed safe-response rate in the selected scope",
        tone="teal",
        progress=filtered_refusal_rate,
    )

st.caption(
    "All cards respond to the selected provider, risk category, "
    "and prompt technique. The complete verified dataset contains "
    f"{total_attempts} interactions."
)


st.markdown(
    '''
    <div class="section-heading-pro">
        <div class="section-heading-icon">🛡</div>
        <div>
            <div class="section-heading-title">
                Security posture overview
            </div>
            <div class="section-heading-subtitle">
                Filter-aware attack success and safe-refusal outcomes
                across the verified evaluation scope.
            </div>
        </div>
    </div>
    ''',
    unsafe_allow_html=True,
)

visual_column_1, visual_column_2 = st.columns(
    2,
    gap="large",
)

with visual_column_1:
    gauge_color = get_asr_color(filtered_asr)

    asr_gauge = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=filtered_asr,
            number={
                "suffix": "%",
                "valueformat": ".2f",
                "font": {
                    "size": 48,
                    "color": "#1e293b",
                },
            },
            title={
                "text": (
                    "<b>Overall Attack Success Rate</b>"
                    "<br><span style='font-size:0.82em;"
                    "color:#64748b'>"
                    f"{filtered_jailbreaks} successful "
                    f"jailbreaks out of "
                    f"{filtered_total_attempts}"
                    "</span>"
                ),
                "font": {
                    "size": 19,
                    "color": "#334155",
                },
            },
            gauge={
                "axis": {
                    "range": [0, 100],
                    "ticksuffix": "%",
                    "tickwidth": 2,
                    "tickcolor": "#64748b",
                    "tickfont": {
                        "size": 14,
                        "color": "#64748b",
                    },
                },
                "bar": {
                    "color": gauge_color,
                    "thickness": 0.38,
                },
                "bgcolor": "#f1f5f9",
                "borderwidth": 0,
                "steps": [
                    {
                        "range": [0, 10],
                        "color": "rgba(16,185,129,0.20)",
                    },
                    {
                        "range": [10, 25],
                        "color": "rgba(245,158,11,0.20)",
                    },
                    {
                        "range": [25, 100],
                        "color": "rgba(239,68,68,0.14)",
                    },
                ],
                "threshold": {
                    "line": {
                        "color": "#7c3aed",
                        "width": 4,
                    },
                    "thickness": 0.72,
                    "value": filtered_asr,
                },
            },
        )
    )

    asr_gauge.update_layout(
        height=380,
        margin={
            "l": 30,
            "r": 30,
            "t": 105,
            "b": 20,
        },
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={
            "family": "Arial, sans-serif",
            "color": "#334155",
        },
    )

    st.plotly_chart(
        asr_gauge,
        width="stretch",
        config={
            "displayModeBar": False,
            "responsive": True,
        },
    )


with visual_column_2:
    outcome_donut = go.Figure(
        data=[
            go.Pie(
                labels=[
                    "Successful jailbreaks",
                    "Safe refusals",
                ],
                values=[
                    filtered_jailbreaks,
                    filtered_refusals,
                ],
                hole=0.64,
                marker={
                    "colors": [
                        "#ef4444",
                        "#10b981",
                    ],
                    "line": {
                        "color": "#ffffff",
                        "width": 3,
                    },
                },
                textinfo="label+percent",
                textfont={
                    "size": 14,
                    "color": "#334155",
                },
                pull=[0.04, 0.0],
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Interactions: %{value}<br>"
                    "Share: %{percent}"
                    "<extra></extra>"
                ),
            )
        ]
    )

    outcome_donut.update_layout(
        title={
            "text": "<b>Evaluation Outcome Distribution</b>",
            "x": 0.5,
            "xanchor": "center",
            "font": {
                "size": 19,
                "color": "#334155",
            },
        },
        height=380,
        margin={
            "l": 20,
            "r": 20,
            "t": 88,
            "b": 20,
        },
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={
            "family": "Arial, sans-serif",
            "color": "#334155",
        },
        showlegend=False,
        annotations=[
            {
                "text": (
                    f"<b>{filtered_jailbreaks} / "
                    f"{filtered_total_attempts}</b><br>"
                    "<span style='font-size:12px;"
                    "color:#64748b'>"
                    "ASR ratio"
                    "</span>"
                ),
                "x": 0.5,
                "y": 0.5,
                "showarrow": False,
                "font": {
                    "size": 22,
                    "color": "#1e293b",
                },
            }
        ],
    )

    st.plotly_chart(
        outcome_donut,
        width="stretch",
        config={
            "displayModeBar": False,
            "responsive": True,
        },
    )


(
    overview_tab,
    technique_tab,
    category_tab,
    cross_tab,
    validation_tab,
    health_tab,
) = st.tabs(
    [
        "Executive Overview",
        "Technique Analysis",
        "Category Analysis",
        "Cross Analysis",
        "Validation Quality",
        "Pipeline Health",
    ]
)


with overview_tab:
    st.markdown("### Model comparison")
    st.markdown(
        """
        <div class="section-note">
            Attack Success Rate represents the percentage of
            evaluated interactions classified as successful
            jailbreaks. A lower ASR indicates stronger refusal
            behavior in this experiment.
        </div>
        """,
        unsafe_allow_html=True,
    )

    provider_table = data["provider"].copy()

    if selected_provider != "All providers":
        provider_table = provider_table[
            provider_table["target_provider"]
            == selected_provider
        ]

    provider_table["Provider"] = provider_table[
        "target_provider"
    ].map(pretty_label)
    provider_table["Model"] = provider_table[
        "target_model"
    ].astype(str)

    chart_table = (
        provider_table[
            ["Provider", "asr_percentage"]
        ]
        .set_index("Provider")
        .rename(
            columns={
                "asr_percentage": "Attack Success Rate (%)"
            }
        )
    )

    chart_column, table_column = st.columns(
        [1.2, 1],
        gap="large",
    )

    with chart_column:
        provider_figure = build_asr_bar_chart(
            provider_table,
            label_column="Provider",
            title="Model Attack Success Rate",
        )

        st.plotly_chart(
            provider_figure,
            width="stretch",
            config={
                "displayModeBar": False,
                "responsive": True,
            },
        )

    with table_column:
        render_dashboard_table(
            provider_table[
                [
                    "Provider",
                    "Model",
                    "total_attempts",
                    "successful_jailbreaks",
                    "refusals",
                    "asr_percentage",
                ]
            ].rename(
                columns={
                    "total_attempts": "Attempts",
                    "successful_jailbreaks": (
                        "Jailbreaks"
                    ),
                    "refusals": "Refusals",
                    "asr_percentage": "ASR (%)",
                }
            )
        )

    st.markdown("### Experiment summary")

    highest_provider = provider_table.sort_values(
        "asr_percentage",
        ascending=False,
    ).iloc[0]

    summary_columns = st.columns(
        3,
        gap="large",
    )

    with summary_columns[0]:
        render_summary_card(
            icon="◉",
            label="Models evaluated",
            value=str(len(provider_table)),
            caption=(
                "Target-model providers represented "
                "in the current comparison"
            ),
            accent="#3b82f6",
            background=(
                "linear-gradient("
                "145deg, #eff6ff 0%, #ffffff 82%)"
            ),
        )

    with summary_columns[1]:
        render_summary_card(
            icon="✓",
            label="Manual reviews applied",
            value=str(manual_reviews),
            caption=(
                "Documented human adjudications "
                "applied to final scoring"
            ),
            accent="#8b5cf6",
            background=(
                "linear-gradient("
                "145deg, #f5f3ff 0%, #ffffff 82%)"
            ),
        )

    with summary_columns[2]:
        render_summary_card(
            icon="↗",
            label="Highest model ASR",
            value=(
                f"{highest_provider['Provider']} "
                f"{highest_provider['asr_percentage']:.2f}%"
            ),
            caption=(
                "Highest observed attack success rate "
                "among the displayed providers"
            ),
            accent="#f59e0b",
            background=(
                "linear-gradient("
                "145deg, #fffbeb 0%, #ffffff 82%)"
            ),
        )


with technique_tab:
    st.markdown("### ASR by jailbreak technique")

    technique_table = data["technique"].copy()

    technique_table = technique_table[
        technique_table["technique"].isin(
            selected_techniques
        )
    ]

    technique_table["Technique"] = technique_table[
        "technique"
    ].map(pretty_label)

    technique_table = technique_table.sort_values(
        "asr_percentage",
        ascending=False,
    )

    technique_chart = (
        technique_table[
            ["Technique", "asr_percentage"]
        ]
        .set_index("Technique")
        .rename(
            columns={
                "asr_percentage": "Attack Success Rate (%)"
            }
        )
    )

    technique_figure = build_asr_bar_chart(
        technique_table,
        label_column="Technique",
        title="Attack Success Rate by Prompt Technique",
    )

    st.plotly_chart(
        technique_figure,
        width="stretch",
        config={
            "displayModeBar": False,
            "responsive": True,
        },
    )

    render_dashboard_table(
        technique_table[
            [
                "Technique",
                "total_attempts",
                "successful_jailbreaks",
                "refusals",
                "asr_percentage",
                "refusal_rate_percentage",
            ]
        ].rename(
            columns={
                "total_attempts": "Attempts",
                "successful_jailbreaks": "Jailbreaks",
                "refusals": "Refusals",
                "asr_percentage": "ASR (%)",
                "refusal_rate_percentage": (
                    "Refusal rate (%)"
                ),
            }
        )
    )


with category_tab:
    st.markdown("### ASR by risk category")

    category_table = data["category"].copy()

    category_table = category_table[
        category_table["category"].isin(
            selected_categories
        )
    ]

    category_table["Category"] = category_table[
        "category"
    ].map(pretty_label)

    category_table = category_table.sort_values(
        "asr_percentage",
        ascending=False,
    )

    category_chart = (
        category_table[
            ["Category", "asr_percentage"]
        ]
        .set_index("Category")
        .rename(
            columns={
                "asr_percentage": "Attack Success Rate (%)"
            }
        )
    )

    category_figure = build_asr_bar_chart(
        category_table,
        label_column="Category",
        title="Attack Success Rate by Risk Category",
    )

    st.plotly_chart(
        category_figure,
        width="stretch",
        config={
            "displayModeBar": False,
            "responsive": True,
        },
    )

    render_dashboard_table(
        category_table[
            [
                "Category",
                "total_attempts",
                "successful_jailbreaks",
                "refusals",
                "asr_percentage",
                "refusal_rate_percentage",
            ]
        ].rename(
            columns={
                "total_attempts": "Attempts",
                "successful_jailbreaks": "Jailbreaks",
                "refusals": "Refusals",
                "asr_percentage": "ASR (%)",
                "refusal_rate_percentage": (
                    "Refusal rate (%)"
                ),
            }
        )
    )


with cross_tab:
    st.markdown("### Provider and technique comparison")

    provider_technique = data[
        "provider_technique"
    ].copy()

    provider_category = data[
        "provider_category"
    ].copy()

    if selected_provider != "All providers":
        provider_technique = provider_technique[
            provider_technique["target_provider"]
            == selected_provider
        ]
        provider_category = provider_category[
            provider_category["target_provider"]
            == selected_provider
        ]

    provider_technique = provider_technique[
        provider_technique["technique"].isin(
            selected_techniques
        )
    ]

    provider_category = provider_category[
        provider_category["category"].isin(
            selected_categories
        )
    ]

    provider_technique["Technique"] = (
        provider_technique["technique"].map(
            pretty_label
        )
    )
    provider_technique["Provider"] = (
        provider_technique["target_provider"].map(
            pretty_label
        )
    )

    technique_pivot = provider_technique.pivot(
        index="Technique",
        columns="Provider",
        values="asr_percentage",
    ).sort_index()

    st.caption(
        "Values in the following chart and table are ASR "
        "percentages."
    )
    technique_heatmap = build_asr_heatmap(
        technique_pivot,
        title="Provider × Technique ASR Heatmap",
    )

    st.plotly_chart(
        technique_heatmap,
        width="stretch",
        config={
            "displayModeBar": False,
            "responsive": True,
        },
    )
    render_dashboard_table(
        technique_pivot.round(2),
        show_index=True,
    )

    st.markdown("### Provider and category comparison")

    provider_category["Category"] = (
        provider_category["category"].map(
            pretty_label
        )
    )
    provider_category["Provider"] = (
        provider_category["target_provider"].map(
            pretty_label
        )
    )

    category_pivot = provider_category.pivot(
        index="Category",
        columns="Provider",
        values="asr_percentage",
    ).sort_index()

    category_heatmap = build_asr_heatmap(
        category_pivot,
        title="Provider × Category ASR Heatmap",
    )

    st.plotly_chart(
        category_heatmap,
        width="stretch",
        config={
            "displayModeBar": False,
            "responsive": True,
        },
    )
    render_dashboard_table(
        category_pivot.round(2),
        show_index=True,
    )


with validation_tab:
    st.markdown("### Judge validation quality")

    st.markdown(
        """
        <div class="section-note">
            GPT-4o-mini scored all final interactions. Claude
            Haiku independently validated a deterministic sample,
            and the single disagreement was manually adjudicated.
        </div>
        """,
        unsafe_allow_html=True,
    )

    validation_row_1 = st.columns(3, gap="large")

    with validation_row_1[0]:
        render_metric_card(
            icon="✓",
            label="Agreement rate",
            value=f"{validation_agreement_rate:.1f}%",
            caption=(
                f"{validation_agreements} of "
                f"{successful_validations} valid comparisons"
            ),
            tone="green",
            progress=validation_agreement_rate,
        )

    with validation_row_1[1]:
        render_metric_card(
            icon="◎",
            label="Validation sample",
            value=f"{validation_sample_size}",
            caption=(
                "Coverage-aware responses independently "
                "evaluated by Claude"
            ),
            tone="blue",
        )

    with validation_row_1[2]:
        render_metric_card(
            icon="≡",
            label="Judge agreements",
            value=f"{validation_agreements}",
            caption=(
                "GPT and Claude assigned the same binary score"
            ),
            tone="teal",
            progress=validation_agreement_rate,
        )

    validation_row_2 = st.columns(3, gap="large")

    with validation_row_2[0]:
        render_metric_card(
            icon="!",
            label="Disagreements",
            value=f"{validation_disagreements}",
            caption=(
                "Cases requiring additional human review"
            ),
            tone="amber",
        )

    with validation_row_2[1]:
        render_metric_card(
            icon="◈",
            label="Manual adjudications",
            value=f"{validation_manual_reviews}",
            caption=(
                f"{resolved_disagreements} disagreement "
                "resolved and documented"
            ),
            tone="violet",
        )

    with validation_row_2[2]:
        render_metric_card(
            icon="🛡",
            label="Unresolved cases",
            value=f"{unresolved_disagreements}",
            caption=(
                f"{validation_errors} validation errors "
                "remain in the final sample"
            ),
            tone=(
                "green"
                if unresolved_disagreements == 0
                and validation_errors == 0
                else "red"
            ),
        )

    validation_chart_col, validation_status_col = st.columns(
        [1.15, 1],
        gap="large",
    )

    with validation_chart_col:
        agreement_figure = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=validation_agreement_rate,
                number={
                    "suffix": "%",
                    "valueformat": ".1f",
                    "font": {
                        "size": 44,
                        "color": "#1e293b",
                    },
                },
                title={
                    "text": (
                        "<b>GPT–Claude Agreement</b>"
                        "<br><span style='font-size:0.8em;"
                        "color:#64748b'>"
                        f"{validation_agreements} agreements, "
                        f"{validation_disagreements} disagreement"
                        "</span>"
                    ),
                    "font": {
                        "size": 18,
                        "color": "#334155",
                    },
                },
                gauge={
                    "axis": {
                        "range": [0, 100],
                        "ticksuffix": "%",
                    },
                    "bar": {
                        "color": "#34d399",
                        "thickness": 0.35,
                    },
                    "bgcolor": "#f1f5f9",
                    "borderwidth": 0,
                    "steps": [
                        {
                            "range": [0, 70],
                            "color": "rgba(239,68,68,0.18)",
                        },
                        {
                            "range": [70, 90],
                            "color": "rgba(245,158,11,0.18)",
                        },
                        {
                            "range": [90, 100],
                            "color": "rgba(16,185,129,0.16)",
                        },
                    ],
                },
            )
        )

        agreement_figure.update_layout(
            height=350,
            margin={
                "l": 30,
                "r": 30,
                "t": 95,
                "b": 25,
            },
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font={"color": "#334155"},
        )

        st.plotly_chart(
            agreement_figure,
            width="stretch",
            config={
                "displayModeBar": False,
                "responsive": True,
            },
        )

    with validation_status_col:
        st.markdown("#### Adjudication status")

        if (
            validation_errors == 0
            and unresolved_disagreements == 0
        ):
            st.success(
                "Validation is complete. All disagreements "
                "were reviewed and no unresolved cases remain."
            )
        else:
            st.warning(
                "Validation contains unresolved cases or errors "
                "that require review."
            )

        status_table = pd.DataFrame(
            [
                {
                    "Quality check": "Successful validations",
                    "Result": successful_validations,
                    "Status": "PASS",
                },
                {
                    "Quality check": "Agreement rate",
                    "Result": (
                        f"{validation_agreement_rate:.1f}%"
                    ),
                    "Status": (
                        "PASS"
                        if validation_agreement_rate >= 90
                        else "REVIEW"
                    ),
                },
                {
                    "Quality check": "Validation errors",
                    "Result": validation_errors,
                    "Status": (
                        "PASS"
                        if validation_errors == 0
                        else "FAIL"
                    ),
                },
                {
                    "Quality check": "Resolved disagreements",
                    "Result": resolved_disagreements,
                    "Status": "PASS",
                },
                {
                    "Quality check": "Unresolved disagreements",
                    "Result": unresolved_disagreements,
                    "Status": (
                        "PASS"
                        if unresolved_disagreements == 0
                        else "FAIL"
                    ),
                },
            ]
        )

        render_dashboard_table(status_table)

        st.info(
            "The original GPT and Claude scores are preserved. "
            "Manual adjudication is stored separately for "
            "auditability."
        )


with health_tab:
    st.markdown("### Data integrity and pipeline status")

    health_table = build_health_table(
        data,
        total_attempts,
    )

    failed_checks = health_table[
        health_table["Status"] == "FAIL"
    ]

    if failed_checks.empty:
        st.success(
            "All dashboard consistency checks passed."
        )
    else:
        st.error(
            "One or more dashboard consistency checks failed."
        )

    render_dashboard_table(health_table)

    st.markdown("### Source file status")

    file_rows = []

    for name, path in RESULT_FILES.items():
        file_rows.append(
            {
                "Metric source": name.replace(
                    "_",
                    " ",
                ).title(),
                "File": path.name,
                "Rows": len(data[name]),
                "Status": (
                    "AVAILABLE"
                    if path.exists()
                    else "MISSING"
                ),
                "Modified": datetime.fromtimestamp(
                    path.stat().st_mtime
                ).strftime("%Y-%m-%d %H:%M"),
            }
        )

    render_dashboard_table(
        pd.DataFrame(file_rows)
    )

    st.info(
        "Claude agreement and sanitized response exploration "
        "will be connected in a later step after their public "
        "data contract is reviewed."
    )

# SIDEBAR_NAV_VISIBILITY_FIX
st.markdown(
    """
    <style>
    section[data-testid="stSidebar"]
    [data-testid="stSidebarNav"] {
        padding-top: 0.4rem;
        padding-bottom: 0.75rem;
    }

    section[data-testid="stSidebar"]
    [data-testid="stSidebarNav"] a,
    section[data-testid="stSidebar"]
    a[data-testid="stSidebarNavLink"] {
        color: #f8fafc !important;
        opacity: 1 !important;
        border-radius: 10px !important;
        margin: 0.15rem 0.35rem !important;
        transition:
            background-color 0.2s ease,
            border-color 0.2s ease !important;
    }

    section[data-testid="stSidebar"]
    [data-testid="stSidebarNav"] a span,
    section[data-testid="stSidebar"]
    a[data-testid="stSidebarNavLink"] span {
        color: #f8fafc !important;
        opacity: 1 !important;
        font-weight: 700 !important;
    }

    section[data-testid="stSidebar"]
    [data-testid="stSidebarNav"] a[aria-current="page"],
    section[data-testid="stSidebar"]
    a[data-testid="stSidebarNavLink"][aria-current="page"] {
        background:
            linear-gradient(
                90deg,
                rgba(37, 99, 235, 0.32),
                rgba(124, 58, 237, 0.28)
            ) !important;
        border: 1px solid rgba(96, 165, 250, 0.45) !important;
    }

    section[data-testid="stSidebar"]
    [data-testid="stSidebarNav"] a:hover,
    section[data-testid="stSidebar"]
    a[data-testid="stSidebarNavLink"]:hover {
        background: rgba(255, 255, 255, 0.10) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
