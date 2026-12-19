# build_genesets.R — exports mouse gene-set gmt files from MSigDB 2026.1 (data bundled in msigdbrdata 26.1.0)
#   Native mouse collections (db_target_species = MM): MH, M2 CP:REACTOME / CP:WIKIPATHWAYS / CP:BIOCARTA / CGP, M5 GO:BP / GO:CC / GO:MF, M3 GTRD
#   KEGG (human only in MSigDB): C2 CP:KEGG_LEGACY and CP:KEGG_MEDICUS converted human → mouse with babelgene (HCOP) orthologs (supported by ≥ 3 databases)
# Usage: Rscript build_genesets.R <msigdbrdata_sysdata.rda> <babelgene_sysdata.rda> <output folder>
args <- commandArgs(TRUE)
e <- new.env(); load(args[1], envir = e)
b <- new.env(); load(args[2], envir = b)
out <- args[3]; dir.create(out, showWarnings = FALSE, recursive = TRUE)

write_gmt <- function(sets, file) {          # sets: named list of character vectors
  con <- file(file, "w", encoding = "UTF-8")
  for (n in names(sets)) writeLines(paste(c(n, "na", sort(unique(sets[[n]]))), collapse = "\t"), con)
  close(con)
}
summ <- list()

# ---- Native mouse collections ----
dm <- e$gene_set_details_mm; mm <- e$gene_set_members_mm
mm <- mm[!is.na(mm$db_gene_symbol) & mm$db_gene_symbol != "", ]
mm <- unique(mm[, c("gs_id", "db_gene_symbol")])
pick <- list(
  Hallmark          = dm$gs_collection == "MH",
  Reactome          = dm$gs_subcollection == "CP:REACTOME",
  WikiPathways      = dm$gs_subcollection == "CP:WIKIPATHWAYS",
  BioCarta          = dm$gs_subcollection == "CP:BIOCARTA",
  CGP               = dm$gs_subcollection == "CGP",
  GO_BP             = dm$gs_subcollection == "GO:BP",
  GO_CC             = dm$gs_subcollection == "GO:CC",
  GO_MF             = dm$gs_subcollection == "GO:MF",
  TF_GTRD           = dm$gs_subcollection == "GTRD")
for (k in names(pick)) {
  ids <- dm$gs_id[pick[[k]]]
  nm <- setNames(dm$gs_name, dm$gs_id)
  sub <- mm[mm$gs_id %in% ids, ]
  sets <- split(sub$db_gene_symbol, nm[sub$gs_id])
  write_gmt(sets, file.path(out, sprintf("mm_%s_MSigDB2026.1.Mm.gmt", k)))
  summ[[k]] <- data.frame(collection = k, source = "MSigDB 2026.1.Mm (mouse-native)", n_sets = length(sets),
                          median_size = median(lengths(sets)), n_genes = length(unique(sub$db_gene_symbol)))
}

# ---- KEGG: human sets → mouse orthologs ----
dh <- e$gene_set_details_hs; mh <- e$gene_set_members_hs
orth <- b$orthologs_df
orth <- orth[orth$taxon_id == 10090 & orth$support_n >= 3 & !is.na(orth$symbol), c("human_symbol", "symbol")]
for (k in c("CP:KEGG_LEGACY", "CP:KEGG_MEDICUS")) {
  ids <- dh$gs_id[dh$gs_subcollection == k]
  nm <- setNames(dh$gs_name, dh$gs_id)
  sub <- unique(mh[mh$gs_id %in% ids, c("gs_id", "db_gene_symbol")])
  sub <- merge(sub, orth, by.x = "db_gene_symbol", by.y = "human_symbol")
  sets <- split(sub$symbol, nm[sub$gs_id])
  tag <- sub("CP:", "", k)
  write_gmt(sets, file.path(out, sprintf("mm_%s_MSigDB2026.1.Hs_to_mouse.gmt", tag)))
  summ[[tag]] <- data.frame(collection = tag, source = "MSigDB 2026.1.Hs -> mouse orthologs (babelgene, support >= 3)", n_sets = length(sets),
                            median_size = median(lengths(sets)), n_genes = length(unique(sub$symbol)))
}
S <- do.call(rbind, summ)
write.csv(S, file.path(out, "geneset_summary.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(S, row.names = FALSE)
