from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db, Customer

bp = Blueprint('customers', __name__)


@bp.route('/')
def index():
    customers = Customer.query.order_by(Customer.name).all()
    return render_template('customers/index.html', customers=customers)


@bp.route('/new', methods=['GET', 'POST'])
def new():
    if request.method == 'POST':
        c = Customer(
            name         = request.form['name'].strip(),
            contact_name = request.form.get('contact_name', '').strip() or None,
            email        = request.form.get('email', '').strip() or None,
            phone        = request.form.get('phone', '').strip() or None,
            address      = request.form.get('address', '').strip() or None,
        )
        db.session.add(c)
        db.session.commit()
        flash(f'Customer "{c.name}" added.', 'success')
        return redirect(url_for('customers.index'))
    return render_template('customers/form.html', customer=None)


@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    c = Customer.query.get_or_404(id)
    if request.method == 'POST':
        c.name         = request.form['name'].strip()
        c.contact_name = request.form.get('contact_name', '').strip() or None
        c.email        = request.form.get('email', '').strip() or None
        c.phone        = request.form.get('phone', '').strip() or None
        c.address      = request.form.get('address', '').strip() or None
        c.active       = 'active' in request.form
        db.session.commit()
        flash(f'Customer "{c.name}" updated.', 'success')
        return redirect(url_for('customers.index'))
    return render_template('customers/form.html', customer=c)


@bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    c = Customer.query.get_or_404(id)
    if c.consignments.count() > 0:
        flash('Cannot delete a customer with existing consignments.', 'danger')
        return redirect(url_for('customers.index'))
    db.session.delete(c)
    db.session.commit()
    flash('Customer deleted.', 'success')
    return redirect(url_for('customers.index'))
