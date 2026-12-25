# 本机未推的字形库改动（12-25 备份，防整拉库时丢）
- 来源：本机数据目录 output/glyph_store 里还没推中心库的改动，等下次字形库发布（`db push --with-glyph` → glyph-db snapshot → upload → pin-verify → set glyph_pin）带上。
- admissions-1224d.jsonl：H-cold-01-1224d 批两条（觜、靳）的入库行；exemplars-1224d与84-5-2.jsonl：对应刻例行（含 84:5:2 那条要退的坏刻例的行，84:5:2 图是「比」，库里记「此」，已在本机 retire，见 evictions-本机.jsonl）。
- 恢复：整拉库前先按这几份把行补回本机 glyph_store，再用 glyph-db 重建。
