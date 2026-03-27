from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from datetime import datetime, timezone
from models import (db, Consignment, ConsignmentStage, Customer, Driver,
                    Vehicle, Trailer, FerrySailing, Island,
                    CONSIGNMENT_STATUSES, STAGE_STATUSES, STAGE_TYPES)

bp = Blueprint('consignments', __name__)


def _next_reference():
    """Generate next consignment reference: SH-YYYYMMDD-NNN"""
    from datetime import date
    today = date.today().strftime('%Y%m%d')
    prefix = f'SH-{today}-'
    last = Consignment.query.filter(
        Consignment.reference.like(f'{prefix}%')
    ).order_by(Consignment.reference.desc()).first()
    if last:
        seq = int(last.reference.split('-')[-1]) + 1
    else:
        seq = 1
    return f'{prefix}{seq:03d}'


@bp.route('/')
def index():
    status_filter = request.args.get('status', '')
    island_filter = request.args.get('island', '')
    q             = request.args.get('q', '').strip()
    page          = request.args.get('page', 1, type=int)

    query = Consignment.query.order_by(Consignment.created_at.desc())

    if status_filter:
        query = query.filter_by(status=status_filter)
    if island_filter:
        query = query.filter_by(destination_island_id=island_filter)
    if q:
        query = query.filter(
            db.or_(
                Consignment.reference.ilike(f'%{q}%'),
                Consignment.description.ilike(f'%{q}%'),
            )
        )

    pagination = query.paginate(page=page, per_page=30, error_out=False)
    islands    = Island.query.order_by(Island.name).all()

    return render_template('consignments/index.html',
                           pagination=pagination,
                           consignments=pagination.items,
                           statuses=CONSIGNMENT_STATUSES,
                           islands=islands,
                           status_filter=status_filter,
                           island_filter=island_filter,
                           q=q)


@bp.route('/new', methods=['GET', 'POST'])
def new():
    customers = Customer.query.filter_by(active=True).order_by(Customer.name).all()
    islands   = Island.query.order_by(Island.name).all()

    if request.method == 'POST':
        c = Consignment(
            reference            = request.form.get('reference', '').strip() or _next_reference(),
            customer_id          = int(request.form['customer_id']),
            description          = request.form.get('description', '').strip() or None,
            weight_kg            = float(request.form['weight_kg']) if request.form.get('weight_kg') else None,
            pallets              = int(request.form['pallets']) if request.form.get('pallets') else None,
            origin_address       = request.form.get('origin_address', '').strip() or None,
            destination_address  = request.form.get('destination_address', '').strip() or None,
            destination_island_id = request.form.get('destination_island_id') or None,
            special_instructions = request.form.get('special_instructions', '').strip() or None,
            price                = float(request.form['price']) if request.form.get('price') else None,
        )
        db.session.add(c)
        db.session.commit()
        flash(f'Consignment {c.reference} created.', 'success')
        return redirect(url_for('consignments.detail', id=c.id))

    return render_template('consignments/form.html',
                           consignment=None,
                           customers=customers,
                           islands=islands,
                           next_ref=_next_reference())


@bp.route('/<int:id>')
def detail(id):
    c = Consignment.query.get_or_404(id)
    drivers  = Driver.query.filter_by(active=True).order_by(Driver.name).all()
    vehicles = Vehicle.query.filter_by(active=True).order_by(Vehicle.registration).all()
    trailers = Trailer.query.filter_by(active=True).order_by(Trailer.number).all()
    # Only show upcoming / today sailings for allocation
    sailings = FerrySailing.query.filter(
        FerrySailing.departure_dt >= datetime.utcnow()
    ).order_by(FerrySailing.departure_dt).limit(60).all()
    return render_template('consignments/detail.html',
                           c=c,
                           drivers=drivers,
                           vehicles=vehicles,
                           trailers=trailers,
                           sailings=sailings,
                           STAGE_TYPES=STAGE_TYPES)


@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    c         = Consignment.query.get_or_404(id)
    customers = Customer.query.filter_by(active=True).order_by(Customer.name).all()
    islands   = Island.query.order_by(Island.name).all()

    if request.method == 'POST':
        c.customer_id           = int(request.form['customer_id'])
        c.description           = request.form.get('description', '').strip() or None
        c.weight_kg             = float(request.form['weight_kg']) if request.form.get('weight_kg') else None
        c.pallets               = int(request.form['pallets']) if request.form.get('pallets') else None
        c.origin_address        = request.form.get('origin_address', '').strip() or None
        c.destination_address   = request.form.get('destination_address', '').strip() or None
        c.destination_island_id = request.form.get('destination_island_id') or None
        c.special_instructions  = request.form.get('special_instructions', '').strip() or None
        c.price                 = float(request.form['price']) if request.form.get('price') else None
        db.session.commit()
        flash('Consignment updated.', 'success')
        return redirect(url_for('consignments.detail', id=c.id))

    return render_template('consignments/form.html',
                           consignment=c,
                           customers=customers,
                           islands=islands,
                           next_ref=None)


@bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    c = Consignment.query.get_or_404(id)
    ref = c.reference
    db.session.delete(c)
    db.session.commit()
    flash(f'Consignment {ref} deleted.', 'success')
    return redirect(url_for('consignments.index'))


# ── Stage management ───────────────────────────────────────────────────────────

@bp.route('/<int:id>/stages/add', methods=['POST'])
def add_stage(id):
    c = Consignment.query.get_or_404(id)
    next_seq = max((s.sequence for s in c.stages), default=0) + 1
    stage = ConsignmentStage(
        consignment_id = c.id,
        sequence       = next_seq,
        stage_type     = request.form.get('stage_type', 'road'),
        origin         = request.form.get('origin', '').strip() or None,
        destination    = request.form.get('destination', '').strip() or None,
    )
    db.session.add(stage)
    db.session.commit()
    flash(f'Stage {next_seq} added.', 'success')
    return redirect(url_for('consignments.detail', id=id))


@bp.route('/<int:id>/stages/<int:stage_id>/allocate', methods=['POST'])
def allocate_stage(id, stage_id):
    stage = ConsignmentStage.query.get_or_404(stage_id)
    if stage.consignment_id != id:
        flash('Stage not found.', 'danger')
        return redirect(url_for('consignments.detail', id=id))

    if stage.stage_type == 'road':
        stage.driver_id  = request.form.get('driver_id') or None
        stage.vehicle_id = request.form.get('vehicle_id') or None
    else:
        stage.trailer_id       = request.form.get('trailer_id') or None
        stage.ferry_sailing_id = request.form.get('ferry_sailing_id') or None

    stage.origin      = request.form.get('origin', stage.origin or '').strip() or None
    stage.destination = request.form.get('destination', stage.destination or '').strip() or None

    db.session.commit()
    flash(f'Stage {stage.sequence} allocated.', 'success')
    return redirect(url_for('consignments.detail', id=id))


@bp.route('/<int:id>/stages/<int:stage_id>/delete', methods=['POST'])
def delete_stage(id, stage_id):
    stage = ConsignmentStage.query.get_or_404(stage_id)
    seq   = stage.sequence
    db.session.delete(stage)
    # Resequence remaining stages
    remaining = ConsignmentStage.query.filter_by(consignment_id=id)\
                    .order_by(ConsignmentStage.sequence).all()
    for i, s in enumerate(remaining, start=1):
        s.sequence = i
    db.session.commit()
    flash(f'Stage {seq} removed.', 'success')
    return redirect(url_for('consignments.detail', id=id))


# ── Quick status update (AJAX) ─────────────────────────────────────────────────

@bp.route('/stages/<int:stage_id>/status', methods=['POST'])
def update_stage_status(stage_id):
    stage  = ConsignmentStage.query.get_or_404(stage_id)
    status = request.json.get('status')
    if status not in dict(STAGE_STATUSES):
        return jsonify({'error': 'invalid status'}), 400
    stage.status = status
    if status == 'delivered':
        stage.delivered_at  = datetime.now(timezone.utc)
        stage.delivered_lat = request.json.get('lat')
        stage.delivered_lon = request.json.get('lon')
    elif status == 'loaded':
        stage.loaded_at = datetime.now(timezone.utc)
    stage.consignment.recalculate_status()
    db.session.commit()
    return jsonify({'ok': True, 'consignment_status': stage.consignment.status})
