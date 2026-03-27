from flask import Blueprint, render_template, request, redirect, url_for, flash
from datetime import datetime, timedelta
from models import db, FerryRoute, FerrySailing

bp = Blueprint('ferries', __name__)

VESSELS = ['MV Earl Sigurd', 'MV Earl Thorfinn']


@bp.route('/')
def index():
    from datetime import date, timezone
    today = datetime.utcnow().date()
    week_start = today
    week_end   = today + timedelta(days=6)

    sailings = FerrySailing.query.filter(
        db.func.date(FerrySailing.departure_dt) >= week_start,
        db.func.date(FerrySailing.departure_dt) <= week_end,
    ).order_by(FerrySailing.departure_dt).all()

    routes = FerryRoute.query.order_by(FerryRoute.name).all()
    return render_template('ferries/index.html',
                           sailings=sailings,
                           routes=routes,
                           vessels=VESSELS,
                           today=today,
                           week_end=week_end)


@bp.route('/new', methods=['GET', 'POST'])
def new():
    routes = FerryRoute.query.order_by(FerryRoute.name).all()
    if request.method == 'POST':
        try:
            dep = datetime.strptime(
                f"{request.form['departure_date']} {request.form['departure_time']}",
                '%Y-%m-%d %H:%M'
            )
            arr_str = f"{request.form.get('arrival_date', '')} {request.form.get('arrival_time', '')}".strip()
            arr = datetime.strptime(arr_str, '%Y-%m-%d %H:%M') if request.form.get('arrival_date') else None

            s = FerrySailing(
                route_id       = int(request.form['route_id']),
                vessel         = request.form['vessel'],
                departure_dt   = dep,
                arrival_dt     = arr,
                capacity_units = int(request.form.get('capacity_units', 10)),
                notes          = request.form.get('notes', '').strip() or None,
            )
            db.session.add(s)
            db.session.commit()
            flash('Sailing added.', 'success')
            return redirect(url_for('ferries.index'))
        except ValueError as e:
            flash(f'Invalid date/time: {e}', 'danger')
    return render_template('ferries/form.html', sailing=None, routes=routes, vessels=VESSELS)


@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    s      = FerrySailing.query.get_or_404(id)
    routes = FerryRoute.query.order_by(FerryRoute.name).all()
    if request.method == 'POST':
        try:
            s.route_id       = int(request.form['route_id'])
            s.vessel         = request.form['vessel']
            s.departure_dt   = datetime.strptime(
                f"{request.form['departure_date']} {request.form['departure_time']}", '%Y-%m-%d %H:%M')
            arr_date = request.form.get('arrival_date', '')
            arr_time = request.form.get('arrival_time', '')
            s.arrival_dt     = datetime.strptime(f"{arr_date} {arr_time}", '%Y-%m-%d %H:%M') \
                               if arr_date and arr_time else None
            s.capacity_units = int(request.form.get('capacity_units', 10))
            s.notes          = request.form.get('notes', '').strip() or None
            db.session.commit()
            flash('Sailing updated.', 'success')
            return redirect(url_for('ferries.index'))
        except ValueError as e:
            flash(f'Invalid date/time: {e}', 'danger')
    return render_template('ferries/form.html', sailing=s, routes=routes, vessels=VESSELS)


@bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    s = FerrySailing.query.get_or_404(id)
    if s.stages:
        flash('Cannot delete a sailing with allocated consignment stages.', 'danger')
        return redirect(url_for('ferries.index'))
    db.session.delete(s)
    db.session.commit()
    flash('Sailing deleted.', 'success')
    return redirect(url_for('ferries.index'))


@bp.route('/bulk', methods=['GET', 'POST'])
def bulk_create():
    """Generate a week's sailings from a pattern."""
    routes = FerryRoute.query.order_by(FerryRoute.name).all()
    if request.method == 'POST':
        route_id  = int(request.form['route_id'])
        vessel    = request.form['vessel']
        capacity  = int(request.form.get('capacity_units', 10))
        dep_time  = request.form['departure_time']
        arr_time  = request.form.get('arrival_time', '')
        week_of   = datetime.strptime(request.form['week_of'], '%Y-%m-%d').date()
        days      = request.form.getlist('days')  # ['0','1','2',...] Mon=0

        created = 0
        for day_str in days:
            day_offset = int(day_str)
            sail_date  = week_of + timedelta(days=day_offset)
            dep_dt     = datetime.strptime(f"{sail_date} {dep_time}", '%Y-%m-%d %H:%M')
            arr_dt     = datetime.strptime(f"{sail_date} {arr_time}", '%Y-%m-%d %H:%M') \
                         if arr_time else None
            s = FerrySailing(
                route_id=route_id, vessel=vessel,
                departure_dt=dep_dt, arrival_dt=arr_dt,
                capacity_units=capacity
            )
            db.session.add(s)
            created += 1

        db.session.commit()
        flash(f'{created} sailing(s) created.', 'success')
        return redirect(url_for('ferries.index'))

    return render_template('ferries/bulk.html', routes=routes, vessels=VESSELS)
