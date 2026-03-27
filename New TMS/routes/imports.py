import io
import pandas as pd
from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db, Consignment, Customer, Island

bp = Blueprint('imports', __name__)

# Column aliases — maps any of these header names to our internal key
COLUMN_MAP = {
    'reference':   ['reference', 'ref', 'consignment ref', 'consignment_ref', 'job ref', 'job_ref'],
    'customer':    ['customer', 'customer name', 'customer_name', 'account', 'account name'],
    'description': ['description', 'goods', 'goods description', 'details', 'commodity'],
    'weight_kg':   ['weight', 'weight_kg', 'weight (kg)', 'kgs', 'kg'],
    'pallets':     ['pallets', 'pallet count', 'pallet_count', 'units', 'pieces'],
    'origin':      ['origin', 'collection address', 'from', 'pickup'],
    'destination': ['destination', 'delivery address', 'to', 'deliver to', 'dropoff'],
    'island':      ['island', 'destination island', 'dest island'],
    'price':       ['price', 'rate', 'charge', 'cost', '£'],
    'notes':       ['notes', 'special instructions', 'instructions', 'remarks'],
}


def _normalise_headers(df):
    """Remap dataframe columns to our internal key names."""
    rename = {}
    for col in df.columns:
        col_lower = col.strip().lower()
        for internal_key, aliases in COLUMN_MAP.items():
            if col_lower in aliases:
                rename[col] = internal_key
                break
    return df.rename(columns=rename)


def _find_or_create_customer(name):
    name = name.strip()
    if not name:
        return None
    c = Customer.query.filter(Customer.name.ilike(name)).first()
    if not c:
        c = Customer(name=name)
        db.session.add(c)
        db.session.flush()
    return c


def _find_island(name):
    if not name:
        return None
    return Island.query.filter(Island.name.ilike(f'%{name.strip()}%')).first()


@bp.route('/', methods=['GET', 'POST'])
def index():
    preview_rows = None
    errors       = []
    filename     = None

    if request.method == 'POST' and 'file' in request.files:
        f = request.files['file']
        if not f.filename:
            flash('No file selected.', 'danger')
            return redirect(url_for('imports.index'))

        filename = f.filename
        try:
            if filename.lower().endswith('.csv'):
                df = pd.read_csv(io.BytesIO(f.read()))
            else:
                df = pd.read_excel(io.BytesIO(f.read()))

            df = _normalise_headers(df)
            df = df.where(pd.notnull(df), None)  # convert NaN → None

            if 'preview' in request.form:
                # Show preview — don't commit yet
                preview_rows = df.head(20).to_dict('records')
                return render_template('imports/index.html',
                                       preview_rows=preview_rows,
                                       columns=list(df.columns),
                                       filename=filename)

            # ── Commit import ──────────────────────────────────────────────
            created = 0
            skipped = 0
            for i, row in df.iterrows():
                ref = str(row.get('reference', '') or '').strip()
                if not ref:
                    from routes.consignments import _next_reference
                    ref = _next_reference()

                # Skip duplicates
                if Consignment.query.filter_by(reference=ref).first():
                    skipped += 1
                    continue

                customer = None
                if row.get('customer'):
                    customer = _find_or_create_customer(str(row['customer']))

                if not customer:
                    errors.append(f'Row {i+2}: no customer — skipped.')
                    skipped += 1
                    continue

                island = _find_island(str(row['island'])) if row.get('island') else None

                try:
                    weight = float(row['weight_kg']) if row.get('weight_kg') is not None else None
                except (ValueError, TypeError):
                    weight = None

                try:
                    pallets = int(float(row['pallets'])) if row.get('pallets') is not None else None
                except (ValueError, TypeError):
                    pallets = None

                try:
                    price = float(row['price']) if row.get('price') is not None else None
                except (ValueError, TypeError):
                    price = None

                c = Consignment(
                    reference            = ref,
                    customer_id          = customer.id,
                    description          = str(row['description']).strip() if row.get('description') else None,
                    weight_kg            = weight,
                    pallets              = pallets,
                    origin_address       = str(row['origin']).strip() if row.get('origin') else None,
                    destination_address  = str(row['destination']).strip() if row.get('destination') else None,
                    destination_island_id = island.id if island else None,
                    special_instructions = str(row['notes']).strip() if row.get('notes') else None,
                    price                = price,
                    source               = 'import',
                )
                db.session.add(c)
                created += 1

            db.session.commit()

            msg = f'{created} consignment(s) imported.'
            if skipped:
                msg += f' {skipped} skipped (duplicate references or missing customer).'
            flash(msg, 'success' if created else 'warning')
            for e in errors[:5]:
                flash(e, 'warning')
            return redirect(url_for('consignments.index'))

        except Exception as e:
            db.session.rollback()
            flash(f'Import failed: {e}', 'danger')

    return render_template('imports/index.html',
                           preview_rows=preview_rows,
                           columns=None,
                           filename=filename)
