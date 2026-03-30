# Dataset Scaffold (10 Pairs)

Muc tieu: tao bo du lieu co nhan that de cham chat luong cho pipeline so sanh van ban phap ly.

## Cau truc

- `dataset/pairs/pair_01` ... `dataset/pairs/pair_10`
- Moi pair gom:
  - `docs/A.*` va `docs/B.*` (pdf/docx/txt)
  - `ground_truth.json` (nhan that)

## Quy trinh gan nhan nhanh

1. Dat tai lieu vao thu muc `docs/` cua tung pair.
2. Chay pipeline:
   - `python main.py --file_a dataset/pairs/pair_01/docs/A.pdf --file_b dataset/pairs/pair_01/docs/B.pdf --reindex`
3. Tao template nhan tu report:
   - `python prepare_ground_truth.py --report output/report.json --out dataset/pairs/pair_01/ground_truth.json`
4. Mo `ground_truth.json` va dien `change_type` cho tung dieu:
   - `added` | `deleted` | `modified`
5. Cham diem:
   - `python evaluate.py --report output/report.json --ground_truth dataset/pairs/pair_01/ground_truth.json`

## Luu y nhan

- `added`: Dieu chi co o ban B.
- `deleted`: Dieu chi co o ban A.
- `modified`: Dieu co o ca hai ben nhung noi dung khac.
- Dieu giong het da bi skip trong report, khong can gan nhan.
