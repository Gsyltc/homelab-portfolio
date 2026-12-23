#!/usr/bin/env python3
"""Calculateur de coût unique multi-plateformes pour l'architecture de données.

Estime le TCO (Total Cost of Ownership) sur 3-5 ans pour les plateformes supportées :
Snowflake, Microsoft Fabric, Databricks, SAP HANA/Datasphere, IBM Guardium, Denodo.

Entrée CLI cohérente entre plateformes : volumétrie (Go), requêtes/mois, rétention (mois), utilisateurs.
Sortie : estimation TCO + hypothèses affichées.

Modèles de prix datés et sourcés (à vérifier à la date d'usage).
"""
import argparse
import sys
from datetime import date, datetime

# Modèles de prix indicatifs (source : tarifs publics des éditeurs, décembre 2024)
# À vérifier et mettre à jour régulièrement ; les prix évoluent selon la région, le contrat, les remises.

PRICING_DATE = date(2024, 12, 1)  # date des hypothèses ci-dessous ; à mettre à jour à chaque revérification
MAX_AGE_DAYS = 365  # au-delà, un avertissement de péremption est affiché

PRICING_MODELS = {
    "snowflake": {
        "credits_per_month_small_warehouse": 100,  # hypothèse : 100 crédits/mois pour un Small warehouse
        "credit_cost_on_demand": 3.0,  # $/crédit (on-demand)
        "storage_cost_per_tb_month": 23.0,  # $/To/mois (on-demand)
        "notes": "Crédits de calcul + stockage ; reserved capacity offre des remises importantes.",
    },
    "fabric": {
        "capacity_f64_hourly_on_demand": 9.0,  # $/heure pour une capacité F64 (~8 CU) on-demand
        "storage_included_tb": 100,  # stockage inclus dans la capacité jusqu'à un certain seuil (hypothèse)
        "notes": "Capacités Fabric partagées entre workloads ; réservation annuelle réduit le coût horaire.",
    },
    "databricks": {
        "dbu_cost_all_purpose": 0.60,  # $/DBU pour un cluster all-purpose
        "dbu_cost_jobs": 0.20,  # $/DBU pour un jobs cluster (moins cher)
        "storage_cost_per_tb_month": 23.0,  # $/To/mois (Azure Data Lake Storage ou S3)
        "notes": "DBUs selon le type de workload ; Photon engine accélère mais peut augmenter le coût par DBU.",
    },
    "sap": {
        "hana_annual_license_small": 50000,  # hypothèse : 50k$/an pour une petite base HANA (très variable)
        "datasphere_monthly": 2000,  # $/mois pour Datasphere (hypothèse)
        "notes": "Très variable selon la taille et le déploiement (on-premise vs cloud) ; contrats pluriannuels réduisent le coût.",
    },
    "guardium": {
        "annual_license_small": 100000,  # hypothèse : 100k$/an pour un petit périmètre (très variable)
        "notes": "Licences perpetual ou SaaS ; dépend du nombre de bases surveillées et des modules activés.",
    },
    "denodo": {
        "annual_license_small": 80000,  # hypothèse : 80k$/an pour un petit périmètre (très variable)
        "notes": "Licences perpetual ou SaaS ; dépend du nombre de sources connectées et du volume virtualisé.",
    },
}


def estimate_snowflake(volume_gb: int, queries_per_month: int, retention_months: int, users: int) -> dict:
    """Estime le TCO Snowflake sur 3 ans."""
    credits = PRICING_MODELS["snowflake"]["credits_per_month_small_warehouse"] * 12 * 3
    credit_cost = credits * PRICING_MODELS["snowflake"]["credit_cost_on_demand"]
    storage_tb = volume_gb / 1024
    storage_cost = storage_tb * PRICING_MODELS["snowflake"]["storage_cost_per_tb_month"] * 12 * 3
    total = credit_cost + storage_cost
    return {
        "platform": "Snowflake",
        "tco_3_years": total,
        "assumptions": {
            "credits_per_month": PRICING_MODELS["snowflake"]["credits_per_month_small_warehouse"],
            "credit_cost_on_demand": PRICING_MODELS["snowflake"]["credit_cost_on_demand"],
            "storage_tb": storage_tb,
            "storage_cost_per_tb_month": PRICING_MODELS["snowflake"]["storage_cost_per_tb_month"],
        },
        "notes": PRICING_MODELS["snowflake"]["notes"],
    }


def estimate_fabric(volume_gb: int, queries_per_month: int, retention_months: int, users: int) -> dict:
    """Estime le TCO Microsoft Fabric sur 3 ans."""
    hourly_cost = PRICING_MODELS["fabric"]["capacity_f64_hourly_on_demand"]
    hours_per_year = 24 * 365  # hypothèse : capacité active 24/7 (à ajuster selon les workloads)
    annual_cost = hourly_cost * hours_per_year
    total_3_years = annual_cost * 3
    return {
        "platform": "Microsoft Fabric",
        "tco_3_years": total_3_years,
        "assumptions": {
            "capacity_f64_hourly_on_demand": hourly_cost,
            "hours_per_year": hours_per_year,
        },
        "notes": PRICING_MODELS["fabric"]["notes"],
    }


def estimate_databricks(volume_gb: int, queries_per_month: int, retention_months: int, users: int) -> dict:
    """Estime le TCO Databricks sur 3 ans."""
    dbu_cost = PRICING_MODELS["databricks"]["dbu_cost_all_purpose"]
    # Hypothèse : 10 DBUs/mois pour un cluster all-purpose (à ajuster selon les workloads)
    dbus_per_month = 10
    annual_dbu_cost = dbus_per_month * dbu_cost * 12
    storage_tb = volume_gb / 1024
    storage_cost = storage_tb * PRICING_MODELS["databricks"]["storage_cost_per_tb_month"] * 12 * 3
    total_3_years = annual_dbu_cost * 3 + storage_cost
    return {
        "platform": "Databricks",
        "tco_3_years": total_3_years,
        "assumptions": {
            "dbus_per_month": dbus_per_month,
            "dbu_cost_all_purpose": dbu_cost,
            "storage_tb": storage_tb,
            "storage_cost_per_tb_month": PRICING_MODELS["databricks"]["storage_cost_per_tb_month"],
        },
        "notes": PRICING_MODELS["databricks"]["notes"],
    }


def estimate_sap(volume_gb: int, queries_per_month: int, retention_months: int, users: int) -> dict:
    """Estime le TCO SAP (HANA / Datasphere) sur 3 ans."""
    hana_annual = PRICING_MODELS["sap"]["hana_annual_license_small"]
    datasphere_annual = PRICING_MODELS["sap"]["datasphere_monthly"] * 12
    total_3_years = (hana_annual + datasphere_annual) * 3
    return {
        "platform": "SAP (HANA / Datasphere)",
        "tco_3_years": total_3_years,
        "assumptions": {
            "hana_annual_license_small": hana_annual,
            "datasphere_monthly": PRICING_MODELS["sap"]["datasphere_monthly"],
        },
        "notes": PRICING_MODELS["sap"]["notes"],
    }


def estimate_guardium(volume_gb: int, queries_per_month: int, retention_months: int, users: int) -> dict:
    """Estime le TCO IBM Guardium sur 3 ans."""
    annual_license = PRICING_MODELS["guardium"]["annual_license_small"]
    total_3_years = annual_license * 3
    return {
        "platform": "IBM Guardium",
        "tco_3_years": total_3_years,
        "assumptions": {
            "annual_license_small": annual_license,
        },
        "notes": PRICING_MODELS["guardium"]["notes"],
    }


def estimate_denodo(volume_gb: int, queries_per_month: int, retention_months: int, users: int) -> dict:
    """Estime le TCO Denodo sur 3 ans."""
    annual_license = PRICING_MODELS["denodo"]["annual_license_small"]
    total_3_years = annual_license * 3
    return {
        "platform": "Denodo",
        "tco_3_years": total_3_years,
        "assumptions": {
            "annual_license_small": annual_license,
        },
        "notes": PRICING_MODELS["denodo"]["notes"],
    }


ESTIMATORS = {
    "snowflake": estimate_snowflake,
    "fabric": estimate_fabric,
    "databricks": estimate_databricks,
    "sap": estimate_sap,
    "guardium": estimate_guardium,
    "denodo": estimate_denodo,
}


def main():
    parser = argparse.ArgumentParser(description="Calculateur de coût multi-plateformes pour l'architecture de données.")
    parser.add_argument("--plateforme", required=True, choices=list(ESTIMATORS.keys()), help="Plateforme à estimer.")
    parser.add_argument("--volume-gb", type=int, default=1000, help="Volumétrie des données (Go). Défaut : 1000 Go.")
    parser.add_argument("--queries-per-month", type=int, default=100000, help="Requêtes par mois. Défaut : 100 000.")
    parser.add_argument("--retention-months", type=int, default=12, help="Rétention des données (mois). Défaut : 12.")
    parser.add_argument("--users", type=int, default=50, help="Nombre d'utilisateurs. Défaut : 50.")
    args = parser.parse_args()

    estimator = ESTIMATORS[args.plateforme]
    result = estimator(args.volume_gb, args.queries_per_month, args.retention_months, args.users)

    print(f"# Estimation TCO — {result['platform']}")
    print(f"\n**TCO 3 ans** : {result['tco_3_years']:,.2f} $")
    print(f"\n## Hypothèses\n")
    for key, value in result["assumptions"].items():
        print(f"- **{key}** : {value}")
    print(f"\n## Notes\n\n{result['notes']}")
    age_days = (date.today() - PRICING_DATE).days
    if age_days > MAX_AGE_DAYS:
        print(f"\n> ⚠️ Hypothèses de prix datées de {age_days // 30} mois (décembre 2024) : périmées, à revérifier auprès des éditeurs avant tout usage.")
    print(f"\n---\n\n*Modèles de prix datés : décembre 2024. À vérifier et mettre à jour régulièrement (source : tarifs publics des éditeurs).*")


if __name__ == "__main__":
    main()
