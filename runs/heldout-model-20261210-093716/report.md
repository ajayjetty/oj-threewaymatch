# Three-way match: heldout

Nothing here is paid or approved. Each invoice is either clear (no mismatch found, for a person to approve) or has its mismatches listed for a person to review.

19 invoices: 6 clear, 13 to review.

## invoices/B01.txt: CVI-20931, PO PO-31001, clear

## invoices/B04.txt: VB-2026-0418, PO PO-32010, clear

## invoices/B07.txt: PHS-INV-778104, PO PO-33100, clear

## invoices_edi.csv@L2: HPE-55120, PO PO-34050, clear

## invoices/B11.txt: TFI-3391, PO PO-35200, clear

## invoices_edi.csv@L5: HPE-55187, PO PO-34051, to review
- Nothing received: line 1: 12 EA billed, no receipt for the 12 EA ordered (invoices_edi.csv line 5; pos.csv line 18)

## invoices_edi.csv@L6: HPE-55190, PO PO-34050, to review
- Unit not on file: line 1: unit SP has no conversion on file (invoices_edi.csv line 6; pos.csv line 15)

## invoices/B02.txt: CVI-20958, PO PO-31002, to review
- Billed more than received: line 2: 10 EA billed so far, 5 EA accepted; 5 EA over (invoices/B02.txt line 11; pos.csv line 6; receipts/RR-31002-A.txt line 5)

## invoices/B05.txt: VB-2026-0457, PO PO-32010, to review
- Price differs: line 1: EUR 39.50/BX billed, EUR 38.90/BX ordered; EUR 1.20 on the line (invoices/B05.txt line 9; pos.csv line 8)

## invoices/B08.txt: PHS-INV-778190, PO PO-33100, to review
- Tax differs: tax $27.84 printed, $0.00 at the rates on file; $27.84 more (invoices/B08.txt line 18; invoices/B08.txt line 7)

## invoices/B12.txt: TFI-3412, PO PO-35201, to review
- Tax differs: tax $8.56 printed, $3.54 at the rates on file; $5.02 more (invoices/B12.txt line 9; invoices/B12.txt line 7)

## invoices/B09.txt: PHS-INV-778215, PO PO-33101, clear

## invoices/B06.txt: VB-2026-0466, PO PO-32010, to review
- Billed more than received: line 1: 20 EA billed so far, 16 EA accepted; 4 EA over (invoices/B06.txt line 9; pos.csv line 9; receipts.csv line 7)
- Billed more than ordered: line 1: 20 EA billed so far, 16 EA ordered; 4 EA over (invoices/B06.txt line 9; pos.csv line 9)

## invoices_edi.csv@L7: HPE-55201, PO PO-34052, to review
- Supplier tax id differs: tax id US196640358 printed, US196640385 on file for the PO's supplier (invoices_edi.csv line 7; suppliers.csv line 5)
- Totals do not add up: total $10.03 printed, the figures add up to $10.30 (invoices_edi.csv line 7)

## invoices/B03.txt: CVI 20931, PO PO-31001, to review
- Duplicate invoice: same as invoices/B01.txt (invoices/B03.txt line 2)

## invoices/B13.txt: VB-2026-0471, PO PO-32011, to review
- Currency differs: billed in USD, ordered in EUR; price and tax not checked (invoices/B13.txt line 13)

## invoices/B10.txt: PHS-INV-778233, PO PO-33101, to review
- Possible duplicate: same as invoices/B09.txt, under another number (invoices/B10.txt line 2; invoices/B10.txt line 19)

## invoices/B14.txt: TFI-3420, PO PO-35202, to review
- Line does not add up: line 1: $88.08 printed, quantity times price is $88.80 (invoices/B14.txt line 7)
- Item not on the order: line 2: TFI-FLR is not on PO-35202 (invoices/B14.txt line 9)

## invoices/B15.txt: PHS-INV-778240, PO PO-33199, to review
- No matching purchase order: PO PO-33199 is not on file (invoices/B15.txt line 3)


Model calls 17, 44,366 tokens in, 9,591 out, $0.3693.
