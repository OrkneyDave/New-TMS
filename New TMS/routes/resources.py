from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db, Driver, Vehicle, Trailer, Island

bp = Blueprint('resources', __name__)


# ── Drivers ────────────────────────────────────────────────────────────────────

@bp.route('/drivers')
def drivers():
    drivers = Driver.query.order_by(Driver.name).all()
    return render_template('resources/drivers.html', drivers=drivers)


@bp.route('/drivers/new', methods=['GET', 'POST'])
def new_driver():
    islands = Island.query.order_by(Island.name).all()
    if request.method == 'POST':
        d = Driver(
            name      = request.form['name'].strip(),
            phone     = request.form.get('phone', '').strip() or None,
            island_id = request.form.get('island_id') or None,
            pin       = request.form.get('pin', '').strip() or None,
        )
        db.session.add(d)
        db.session.commit()
        flash(f'Driver "{d.name}" added.', 'success')
        return redirect(url_for('resources.drivers'))
    return render_template('resources/driver_form.html', driver=None, islands=islands)


@bp.route('/drivers/<int:id>/edit', methods=['GET', 'POST'])
def edit_driver(id):
    d = Driver.query.get_or_404(id)
    islands = Island.query.order_by(Island.name).all()
    if request.method == 'POST':
        d.name      = request.form['name'].strip()
        d.phone     = request.form.get('phone', '').strip() or None
        d.island_id = request.form.get('island_id') or None
        d.pin       = request.form.get('pin', '').strip() or None
        d.active    = 'active' in request.form
        db.session.commit()
        flash(f'Driver "{d.name}" updated.', 'success')
        return redirect(url_for('resources.drivers'))
    return render_template('resources/driver_form.html', driver=d, islands=islands)


@bp.route('/drivers/<int:id>/delete', methods=['POST'])
def delete_driver(id):
    d = Driver.query.get_or_404(id)
    if d.stages:
        flash('Cannot delete a driver with allocated stages.', 'danger')
        return redirect(url_for('resources.drivers'))
    db.session.delete(d)
    db.session.commit()
    flash('Driver deleted.', 'success')
    return redirect(url_for('resources.drivers'))


# ── Vehicles ───────────────────────────────────────────────────────────────────

@bp.route('/vehicles')
def vehicles():
    vehicles = Vehicle.query.order_by(Vehicle.registration).all()
    return render_template('resources/vehicles.html', vehicles=vehicles)


@bp.route('/vehicles/new', methods=['GET', 'POST'])
def new_vehicle():
    islands = Island.query.order_by(Island.name).all()
    if request.method == 'POST':
        v = Vehicle(
            registration = request.form['registration'].strip().upper(),
            vehicle_type = request.form.get('vehicle_type', 'rigid'),
            description  = request.form.get('description', '').strip() or None,
            island_id    = request.form.get('island_id') or None,
        )
        db.session.add(v)
        db.session.commit()
        flash(f'Vehicle "{v.registration}" added.', 'success')
        return redirect(url_for('resources.vehicles'))
    return render_template('resources/vehicle_form.html', vehicle=None, islands=islands)


@bp.route('/vehicles/<int:id>/edit', methods=['GET', 'POST'])
def edit_vehicle(id):
    v = Vehicle.query.get_or_404(id)
    islands = Island.query.order_by(Island.name).all()
    if request.method == 'POST':
        v.registration = request.form['registration'].strip().upper()
        v.vehicle_type = request.form.get('vehicle_type', 'rigid')
        v.description  = request.form.get('description', '').strip() or None
        v.island_id    = request.form.get('island_id') or None
        v.active       = 'active' in request.form
        db.session.commit()
        flash(f'Vehicle "{v.registration}" updated.', 'success')
        return redirect(url_for('resources.vehicles'))
    return render_template('resources/vehicle_form.html', vehicle=v, islands=islands)


@bp.route('/vehicles/<int:id>/delete', methods=['POST'])
def delete_vehicle(id):
    v = Vehicle.query.get_or_404(id)
    if v.stages:
        flash('Cannot delete a vehicle with allocated stages.', 'danger')
        return redirect(url_for('resources.vehicles'))
    db.session.delete(v)
    db.session.commit()
    flash('Vehicle deleted.', 'success')
    return redirect(url_for('resources.vehicles'))


# ── Trailers ───────────────────────────────────────────────────────────────────

@bp.route('/trailers')
def trailers():
    trailers = Trailer.query.order_by(Trailer.number).all()
    return render_template('resources/trailers.html', trailers=trailers)


@bp.route('/trailers/new', methods=['GET', 'POST'])
def new_trailer():
    if request.method == 'POST':
        t = Trailer(
            number      = request.form['number'].strip(),
            description = request.form.get('description', '').strip() or None,
        )
        db.session.add(t)
        db.session.commit()
        flash(f'Trailer "{t.number}" added.', 'success')
        return redirect(url_for('resources.trailers'))
    return render_template('resources/trailer_form.html', trailer=None)


@bp.route('/trailers/<int:id>/edit', methods=['GET', 'POST'])
def edit_trailer(id):
    t = Trailer.query.get_or_404(id)
    if request.method == 'POST':
        t.number      = request.form['number'].strip()
        t.description = request.form.get('description', '').strip() or None
        t.active      = 'active' in request.form
        db.session.commit()
        flash(f'Trailer "{t.number}" updated.', 'success')
        return redirect(url_for('resources.trailers'))
    return render_template('resources/trailer_form.html', trailer=t)


@bp.route('/trailers/<int:id>/delete', methods=['POST'])
def delete_trailer(id):
    t = Trailer.query.get_or_404(id)
    if t.stages:
        flash('Cannot delete a trailer with allocated stages.', 'danger')
        return redirect(url_for('resources.trailers'))
    db.session.delete(t)
    db.session.commit()
    flash('Trailer deleted.', 'success')
    return redirect(url_for('resources.trailers'))
