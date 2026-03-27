from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session, jsonify)
from datetime import datetime, timezone
from models import db, Driver, ConsignmentStage, Consignment

bp = Blueprint('driver', __name__)


@bp.route('/')
def index():
    """Driver login — select name and enter PIN."""
    drivers = Driver.query.filter_by(active=True).order_by(Driver.name).all()
    return render_template('driver/index.html', drivers=drivers)


@bp.route('/login', methods=['POST'])
def login():
    driver_id = request.form.get('driver_id', type=int)
    pin       = request.form.get('pin', '').strip()
    driver    = Driver.query.get_or_404(driver_id)

    if driver.pin and driver.pin != pin:
        flash('Incorrect PIN. Please try again.', 'danger')
        return redirect(url_for('driver.index'))

    session['driver_id']   = driver.id
    session['driver_name'] = driver.name
    return redirect(url_for('driver.loads'))


@bp.route('/logout')
def logout():
    session.pop('driver_id', None)
    session.pop('driver_name', None)
    return redirect(url_for('driver.index'))


def _require_driver():
    """Return the logged-in driver or None."""
    driver_id = session.get('driver_id')
    if not driver_id:
        return None
    return Driver.query.get(driver_id)


@bp.route('/loads')
def loads():
    driver = _require_driver()
    if not driver:
        flash('Please select your name to continue.', 'warning')
        return redirect(url_for('driver.index'))

    # All pending / loaded road stages allocated to this driver
    stages = ConsignmentStage.query.join(Consignment).filter(
        ConsignmentStage.driver_id == driver.id,
        ConsignmentStage.stage_type == 'road',
        ConsignmentStage.status.in_(['pending', 'loaded']),
        Consignment.status != 'cancelled',
    ).order_by(Consignment.reference).all()

    return render_template('driver/loads.html', driver=driver, stages=stages)


@bp.route('/stages/<int:stage_id>')
def stage_detail(stage_id):
    driver = _require_driver()
    if not driver:
        return redirect(url_for('driver.index'))
    stage = ConsignmentStage.query.get_or_404(stage_id)
    if stage.driver_id != driver.id:
        flash('This stage is not allocated to you.', 'danger')
        return redirect(url_for('driver.loads'))
    return render_template('driver/stage.html', driver=driver, stage=stage)


@bp.route('/stages/<int:stage_id>/mark-loaded', methods=['POST'])
def mark_loaded(stage_id):
    driver = _require_driver()
    if not driver:
        return redirect(url_for('driver.index'))
    stage = ConsignmentStage.query.get_or_404(stage_id)
    if stage.driver_id != driver.id:
        flash('Not authorised.', 'danger')
        return redirect(url_for('driver.loads'))

    stage.status    = 'loaded'
    stage.loaded_at = datetime.now(timezone.utc)
    stage.consignment.recalculate_status()
    db.session.commit()
    flash('Consignment marked as loaded.', 'success')
    return redirect(url_for('driver.loads'))


@bp.route('/stages/<int:stage_id>/deliver', methods=['GET', 'POST'])
def deliver(stage_id):
    driver = _require_driver()
    if not driver:
        return redirect(url_for('driver.index'))
    stage = ConsignmentStage.query.get_or_404(stage_id)
    if stage.driver_id != driver.id:
        flash('Not authorised.', 'danger')
        return redirect(url_for('driver.loads'))

    if request.method == 'POST':
        stage.status        = 'delivered'
        stage.delivered_at  = datetime.now(timezone.utc)
        stage.delivered_lat = request.form.get('lat', type=float)
        stage.delivered_lon = request.form.get('lon', type=float)
        stage.delivery_notes = request.form.get('notes', '').strip() or None
        stage.consignment.recalculate_status()
        db.session.commit()
        flash(f'Delivery confirmed for {stage.consignment.reference}.', 'success')
        return redirect(url_for('driver.loads'))

    return render_template('driver/deliver.html', driver=driver, stage=stage)
