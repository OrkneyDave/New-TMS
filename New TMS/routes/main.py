from flask import Blueprint, render_template
from datetime import datetime, timedelta, timezone
from models import db, Consignment, ConsignmentStage, FerrySailing, Driver

bp = Blueprint('main', __name__)


@bp.route('/')
def dashboard():
    today = datetime.now(timezone.utc).date()
    tomorrow = today + timedelta(days=1)

    # Counts for summary cards
    pending_count     = Consignment.query.filter_by(status='pending').count()
    in_progress_count = Consignment.query.filter_by(status='in_progress').count()
    delivered_today   = Consignment.query.filter(
        Consignment.status == 'delivered',
        db.func.date(Consignment.updated_at) == today
    ).count()
    uninvoiced_count  = Consignment.query.filter_by(
        status='delivered', invoiced=False
    ).count()

    # Stages awaiting allocation (no driver/vehicle and no ferry sailing)
    unallocated_stages = ConsignmentStage.query.filter(
        ConsignmentStage.status == 'pending',
        ConsignmentStage.stage_type == 'road',
        ConsignmentStage.driver_id.is_(None),
    ).count()

    # Today's and tomorrow's ferry sailings
    sailings_today = FerrySailing.query.filter(
        db.func.date(FerrySailing.departure_dt) == today
    ).order_by(FerrySailing.departure_dt).all()

    sailings_tomorrow = FerrySailing.query.filter(
        db.func.date(FerrySailing.departure_dt) == tomorrow
    ).order_by(FerrySailing.departure_dt).all()

    # Recent consignments
    recent = Consignment.query.order_by(Consignment.created_at.desc()).limit(10).all()

    return render_template('dashboard.html',
                           pending_count=pending_count,
                           in_progress_count=in_progress_count,
                           delivered_today=delivered_today,
                           uninvoiced_count=uninvoiced_count,
                           unallocated_stages=unallocated_stages,
                           sailings_today=sailings_today,
                           sailings_tomorrow=sailings_tomorrow,
                           recent=recent,
                           today=today)
