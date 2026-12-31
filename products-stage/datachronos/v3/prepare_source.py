"""Project an official OGL public spending CSV without supplier names, postcodes or narrative."""

import csv, collections, datetime as dt, hashlib, json, pathlib, re, sys
from decimal import Decimal

URL = 'https://assets.publishing.service.gov.uk/media/69e8aee6d36883a64473b821/dft-spending-over-25000-december-2025.csv'
SOURCE = 'https://www.gov.uk/government/publications/dft-spending-over-25000-december-2025'
LICENCE = 'https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/'
EXPECTED = '3f7cc785878163a0d544127131f650427bd69e979dcaa631f596bd85a7b2c77b'


def prepare(raw):
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError('source revision changed; manual re-pin required')
    rows = list(csv.reader(raw.decode('cp1252').splitlines()))
    if rows[0] != [
        'Department Family',
        'Entity',
        'Date',
        'Expense Type',
        'Expense Area ',
        'Supplier',
        'Transaction No',
        'Item Text',
        ' £ ',
        'Postal Code',
    ]:
        raise ValueError('source schema drift')
    selected = []
    quarantined = []
    txids = []
    for ordinal, row in enumerate(rows[1:], 2):
        if len(row) != 10:
            quarantined.append({'ordinal': ordinal, 'reason': 'COLUMN_COUNT'})
            continue
        if row[1] != 'Department for Transport':
            continue
        try:
            date = dt.datetime.strptime(row[2].strip(), '%d/%m/%Y').date().isoformat()
            value = row[8].strip().replace('£', '').replace(',', '')
            if not re.fullmatch(r'-?\d+\.\d{2}', value):
                raise ValueError('AMOUNT_FORMAT')
            amount = int(Decimal(value) * 100)
            account = row[4].strip()
            expense_type = row[3].strip()
            if not account or not expense_type or abs(amount) > 10**12:
                raise ValueError('MISSING_OR_RANGE')
        except (ValueError, ArithmeticError):
            quarantined.append({'ordinal': ordinal, 'reason': 'DATE_AMOUNT_OR_CATEGORY'})
            continue
        selected.append(
            {
                'event_id': f'dft-row-{ordinal}',
                'source_ordinal': ordinal,
                'effective_on': date,
                'account': account,
                'expense_type': expense_type,
                'amount_pence': amount,
            }
        )
        txids.append(row[6])
    summary = {
        'source_url': URL,
        'publisher': 'Department for Transport, UK',
        'source_page': SOURCE,
        'licence': 'Open Government Licence v3.0',
        'licence_url': LICENCE,
        'source_sha256': EXPECTED,
        'source_rows': len(rows) - 1,
        'selected_rows': len(selected),
        'selection': 'Entity exactly Department for Transport (all matching rows)',
        'quarantine': quarantined,
        'duplicate_transaction_number_rows': sum(
            n - 1 for n in collections.Counter(txids).values()
        ),
        'source_sum_pence': str(sum(x['amount_pence'] for x in selected)),
        'projection': 'Supplier, transaction number, free-text narrative and postal code omitted. Ordinal IDs preserve repeated invoice line items.',
    }
    return {'manifest': summary, 'rows': selected}


if __name__ == '__main__':
    raw = pathlib.Path(sys.argv[1]).read_bytes()
    target = pathlib.Path(sys.argv[2])
    target.write_text(json.dumps(prepare(raw), indent=2) + '\n')
