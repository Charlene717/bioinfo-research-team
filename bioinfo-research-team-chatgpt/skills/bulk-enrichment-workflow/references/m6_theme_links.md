# M6 主題關聯

## 主題之間的關聯網絡

1. 每個主題 × 方向（至少 3 組集合）取**核心 leading-edge 基因**：在該主題集合的 leading-edge 中出現 ≥ max(2, 20%) 次的基因，最多 40 個（不足 15 個時取出現次數最多的前 15 個）。
2. 兩兩計算 Jaccard 指數；Jaccard ≥ 0.08 的兩個主題連線。
3. 以 NetworkX `greedy_modularity_communities` 分模組。
4. 圖：節點大小＝集合數、顏色＝方向，邊寬＝Jaccard；每個模組列出共用最多的基因。

只供閱讀，不是統計檢定。

## 選做：與網絡分群比較（EnrichmentMap 式）

想知道「規則分類」是否合理時才做：

- 以顯著集合為節點、集合間基因重疊（Jaccard 或 overlap coefficient）為邊，用 python-igraph＋leidenalg 分群。
- 比較指標：群內 leading-edge 基因的平均 Jaccard、孤立節點比例、群數，以及不同門檻或方法之間的 adjusted Rand index（scikit-learn）。
- 也可比較「拿掉人工更正」後原規則有多少集合改變。
- 經驗：網絡群的基因較一致，但孤立節點多、群數多、對門檻敏感；沒有一個方案在所有指標都較好。不要自行取代原分類，把比較結果交給使用者決定。
