# Three-way match: dev

Nothing here is paid or approved. Each invoice is either clear (no mismatch found, for a person to approve) or has its mismatches listed for a person to review.

15 invoices: 3 clear, 12 to review.

## invoices/A01.txt: BWL-1043, PO PO-4410, clear

## invoices_edi.csv@L2: KF-88120, PO PO-5120, clear

## invoices/A02.txt: BWL-1051, PO PO-4411, to review
- Nothing received: line 2: 400 EA billed, no receipt for the 400 EA ordered (invoices/A02.txt line 12; pos.csv line 6)

## invoices/A04.txt: MMD-50071, PO PO-6031, to review
- Billed more than received: line 2: 200 EA billed so far, 180 EA accepted; 20 EA over (invoices/A04.txt line 10; pos.csv line 14; receipts/DN-6031.txt line 5)

## invoices/A07.txt: OP-22817, PO PO-7002, to review
- Item not on the order: line 1: the item is not in the item list (invoices/A07.txt line 9)
- Item not on the order: line 2: the item is not in the item list (invoices/A07.txt line 10)
- Item not on the order: line 3: the item is not in the item list (invoices/A07.txt line 11)

## invoices/A05.txt: MMD-50088, PO PO-6032, to review
- Tax differs: tax $35.44 printed, $33.41 at the rates on file; $2.03 more (invoices/A05.txt line 11; invoices/A05.txt line 8)

## invoices_edi.csv@L5: KF-88174, PO PO-5120, to review
- Price differs: line 1: $18.90/BX billed, $18.00/BX ordered; $3.60 on the line (invoices_edi.csv line 5; pos.csv line 8)

## invoices/A09.txt: BWL-1060, PO PO-4412, clear

## invoices/A03.txt: BWL-1043, PO PO-4410, to review
- Duplicate invoice: same as invoices/A01.txt (invoices/A03.txt line 6)

## invoices_edi.csv@L6: KF-88190, PO PO-5121, to review
- Billed more than received: line 1: 1,000 EA billed so far, 800 EA accepted; 200 EA over (invoices_edi.csv line 6; pos.csv line 11; receipts.csv line 10)

## invoices/A08.txt: OP-22903, PO PO-7002, to review
- Possible duplicate: same as invoices/A07.txt, under another number (invoices/A08.txt line 3; invoices/A08.txt line 15)

## invoices/A06.txt: MMD50071, PO PO-6031, to review
- Duplicate invoice: same as invoices/A04.txt (invoices/A06.txt line 4)

## invoices/A10.txt: OP-22950, PO PO-9999, to review
- No matching purchase order: PO PO-9999 is not on file (invoices/A10.txt line 5)

## invoices/A11.txt: OP-22961, PO PO-7003, to review
- Supplier tax id differs: tax id US529084471 printed, US529084417 on file for the PO's supplier (invoices/A11.txt line 2; suppliers.csv line 5)
- Item not on the order: line 1: the item is not in the item list (invoices/A11.txt line 9)
- Totals do not add up: total $58.64 printed, the figures add up to $58.46 (invoices/A11.txt line 13)

## invoices_edi.csv@L7: KF-88201, PO PO-5122, to review
- Line does not add up: line 1: $13.50 printed, quantity times price is $12.50 (invoices_edi.csv line 7)
- Item not on the order: line 2: KF-N6 is not on PO-5122 (invoices_edi.csv line 8)


Model calls 12, 30,107 tokens in, 7,510 out, $0.2706.
