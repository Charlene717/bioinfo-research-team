"""Single source of file names and URLs for the two public cohorts and the one reference table.

config/config.yaml has no download section (accessions and expected cell numbers only), so the
URLs live here; they are copied verbatim into data/README.md by analysis/09.
"""
from __future__ import annotations

from .common import RAW, OBJECTS, REFERENCE

GEO_FTP = "https://ftp.ncbi.nlm.nih.gov/geo/series"

DATASETS = {
    "SMC": {
        "accession": "GSE132465",
        "base_url": f"{GEO_FTP}/GSE132nnn/GSE132465/suppl/",
        "counts": "GSE132465_GEO_processed_CRC_10X_raw_UMI_count_matrix.txt.gz",
        "annotation": "GSE132465_GEO_processed_CRC_10X_cell_annotation.txt.gz",
    },
    "KUL3": {
        "accession": "GSE144735",
        "base_url": f"{GEO_FTP}/GSE144nnn/GSE144735/suppl/",
        "counts": "GSE144735_processed_KUL3_CRC_10X_raw_UMI_count_matrix.txt.gz",
        "annotation": "GSE144735_processed_KUL3_CRC_10X_annotation.txt.gz",
    },
}

GENE_INFO = {
    "url": "https://ftp.ncbi.nlm.nih.gov/gene/DATA/GENE_INFO/Mammalia/Homo_sapiens.gene_info.gz",
    "file": "Homo_sapiens.gene_info.gz",
}

COHORTS = list(DATASETS)  # processing order


def raw_file(cohort: str, kind: str):
    d = DATASETS[cohort]
    return RAW / d["accession"] / d[kind]


def h5ad_path(cohort: str):
    return OBJECTS / f"{cohort}_counts.h5ad"


def gene_info_path():
    return REFERENCE / GENE_INFO["file"]
