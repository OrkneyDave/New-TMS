from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


# ── Reference data ────────────────────────────────────────────────────────────

class Island(db.Model):
    __tablename__ = 'islands'
    id   = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False, unique=True)

    def __repr__(self):
        return f'<Island {self.name}>'


class Port(db.Model):
    __tablename__ = 'ports'
    id        = db.Column(db.Integer, primary_key=True)
    name      = db.Column(db.String(80), nullable=False)
    island_id = db.Column(db.Integer, db.ForeignKey('islands.id'), nullable=False)
    island    = db.relationship('Island', backref='ports')

    def __repr__(self):
        return f'<Port {self.name}>'


# ── Ferry network ─────────────────────────────────────────────────────────────

class FerryRoute(db.Model):
    __tablename__ = 'ferry_routes'
    id              = db.Column(db.Integer, primary_key=True)
    name            = db.Column(db.String(120), nullable=False)
    origin_port_id  = db.Column(db.Integer, db.ForeignKey('ports.id'), nullable=False)
    dest_port_id    = db.Column(db.Integer, db.ForeignKey('ports.id'), nullable=False)
    origin_port     = db.relationship('Port', foreign_keys=[origin_port_id])
    dest_port       = db.relationship('Port', foreign_keys=[dest_port_id])
    sailings        = db.relationship('FerrySailing', backref='route',
                                      lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<FerryRoute {self.name}>'


class FerrySailing(db.Model):
    __tablename__ = 'ferry_sailings'
    id              = db.Column(db.Integer, primary_key=True)
    route_id        = db.Column(db.Integer, db.ForeignKey('ferry_routes.id'), nullable=False)
    vessel          = db.Column(db.String(80), nullable=False)
    departure_dt    = db.Column(db.DateTime, nullable=False)
    arrival_dt      = db.Column(db.DateTime, nullable=True)
    # Max trailer units this sailing can take (ro-ro capacity)
    capacity_units  = db.Column(db.Integer, default=10)
    notes           = db.Column(db.Text, nullable=True)

    @property
    def booked_units(self):
        return sum(1 for s in self.stages if s.status != 'cancelled')

    @property
    def available_units(self):
        return max(0, self.capacity_units - self.booked_units)

    @property
    def departure_display(self):
        return self.departure_dt.strftime('%d %b %Y %H:%M')

    def __repr__(self):
        return f'<FerrySailing {self.vessel} {self.departure_dt}>'


# ── Resources ─────────────────────────────────────────────────────────────────

class Customer(db.Model):
    __tablename__ = 'customers'
    id              = db.Column(db.Integer, primary_key=True)
    name            = db.Column(db.String(120), nullable=False)
    contact_name    = db.Column(db.String(120), nullable=True)
    email           = db.Column(db.String(120), nullable=True)
    phone           = db.Column(db.String(40), nullable=True)
    address         = db.Column(db.Text, nullable=True)
    quickbooks_id   = db.Column(db.String(40), nullable=True)  # QB customer ID
    active          = db.Column(db.Boolean, default=True)
    consignments    = db.relationship('Consignment', backref='customer', lazy='dynamic')

    def __repr__(self):
        return f'<Customer {self.name}>'


class Driver(db.Model):
    __tablename__ = 'drivers'
    id        = db.Column(db.Integer, primary_key=True)
    name      = db.Column(db.String(80), nullable=False)
    phone     = db.Column(db.String(40), nullable=True)
    island_id = db.Column(db.Integer, db.ForeignKey('islands.id'), nullable=True)
    island    = db.relationship('Island', backref='drivers')
    pin       = db.Column(db.String(6), nullable=True)   # simple 4-digit PIN for driver app
    active    = db.Column(db.Boolean, default=True)

    def __repr__(self):
        return f'<Driver {self.name}>'


class Vehicle(db.Model):
    __tablename__ = 'vehicles'
    TYPES = [('rigid', 'Rigid'), ('artic', 'Artic Tractor Unit')]
    id           = db.Column(db.Integer, primary_key=True)
    registration = db.Column(db.String(20), nullable=False, unique=True)
    vehicle_type = db.Column(db.String(20), nullable=False, default='rigid')
    description  = db.Column(db.String(120), nullable=True)
    island_id    = db.Column(db.Integer, db.ForeignKey('islands.id'), nullable=True)
    island       = db.relationship('Island', backref='vehicles')
    active       = db.Column(db.Boolean, default=True)

    @property
    def type_display(self):
        return dict(self.TYPES).get(self.vehicle_type, self.vehicle_type)

    def __repr__(self):
        return f'<Vehicle {self.registration}>'


class Trailer(db.Model):
    __tablename__ = 'trailers'
    id          = db.Column(db.Integer, primary_key=True)
    number      = db.Column(db.String(20), nullable=False, unique=True)
    description = db.Column(db.String(120), nullable=True)
    active      = db.Column(db.Boolean, default=True)

    def __repr__(self):
        return f'<Trailer {self.number}>'


# ── Consignments ──────────────────────────────────────────────────────────────

CONSIGNMENT_STATUSES = [
    ('pending',     'Pending'),
    ('in_progress', 'In Progress'),
    ('delivered',   'Delivered'),
    ('cancelled',   'Cancelled'),
]

STAGE_STATUSES = [
    ('pending',   'Pending'),
    ('loaded',    'Loaded'),
    ('delivered', 'Delivered'),
    ('cancelled', 'Cancelled'),
]

STAGE_TYPES = [
    ('road',  'Road'),
    ('ferry', 'Ferry'),
]


class Consignment(db.Model):
    __tablename__ = 'consignments'
    id                  = db.Column(db.Integer, primary_key=True)
    reference           = db.Column(db.String(40), nullable=False, unique=True)
    customer_id         = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    description         = db.Column(db.Text, nullable=True)
    weight_kg           = db.Column(db.Float, nullable=True)
    pallets             = db.Column(db.Integer, nullable=True)
    origin_address      = db.Column(db.Text, nullable=True)
    destination_address = db.Column(db.Text, nullable=True)
    destination_island_id = db.Column(db.Integer, db.ForeignKey('islands.id'), nullable=True)
    destination_island  = db.relationship('Island')
    special_instructions = db.Column(db.Text, nullable=True)
    status              = db.Column(db.String(20), default='pending', nullable=False)
    price               = db.Column(db.Float, nullable=True)       # £ excl VAT
    invoiced            = db.Column(db.Boolean, default=False)
    invoice_ref         = db.Column(db.String(40), nullable=True)  # QB invoice ref
    created_at          = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at          = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                                    onupdate=lambda: datetime.now(timezone.utc))
    source              = db.Column(db.String(20), default='manual')  # manual / import / email
    stages              = db.relationship('ConsignmentStage', backref='consignment',
                                          order_by='ConsignmentStage.sequence',
                                          cascade='all, delete-orphan')

    @property
    def status_display(self):
        return dict(CONSIGNMENT_STATUSES).get(self.status, self.status)

    @property
    def status_colour(self):
        return {
            'pending': 'warning',
            'in_progress': 'primary',
            'delivered': 'success',
            'cancelled': 'secondary',
        }.get(self.status, 'light')

    def recalculate_status(self):
        """Derive consignment status from its stages."""
        if not self.stages:
            return
        statuses = [s.status for s in self.stages]
        if all(s == 'delivered' for s in statuses):
            self.status = 'delivered'
        elif any(s in ('loaded', 'delivered') for s in statuses):
            self.status = 'in_progress'
        elif all(s == 'cancelled' for s in statuses):
            self.status = 'cancelled'
        else:
            self.status = 'pending'

    def __repr__(self):
        return f'<Consignment {self.reference}>'


class ConsignmentStage(db.Model):
    __tablename__ = 'consignment_stages'
    id                = db.Column(db.Integer, primary_key=True)
    consignment_id    = db.Column(db.Integer, db.ForeignKey('consignments.id'), nullable=False)
    sequence          = db.Column(db.Integer, nullable=False, default=1)
    stage_type        = db.Column(db.String(10), nullable=False, default='road')  # road / ferry
    origin            = db.Column(db.String(120), nullable=True)
    destination       = db.Column(db.String(120), nullable=True)

    # Road-leg resources
    driver_id         = db.Column(db.Integer, db.ForeignKey('drivers.id'), nullable=True)
    vehicle_id        = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=True)
    driver            = db.relationship('Driver', backref='stages')
    vehicle           = db.relationship('Vehicle', backref='stages')

    # Ferry-leg resources
    trailer_id        = db.Column(db.Integer, db.ForeignKey('trailers.id'), nullable=True)
    ferry_sailing_id  = db.Column(db.Integer, db.ForeignKey('ferry_sailings.id'), nullable=True)
    trailer           = db.relationship('Trailer', backref='stages')
    ferry_sailing     = db.relationship('FerrySailing', backref='stages')

    # Status & proof of delivery
    status            = db.Column(db.String(20), default='pending', nullable=False)
    loaded_at         = db.Column(db.DateTime, nullable=True)
    delivered_at      = db.Column(db.DateTime, nullable=True)
    delivered_lat     = db.Column(db.Float, nullable=True)
    delivered_lon     = db.Column(db.Float, nullable=True)
    delivery_notes    = db.Column(db.Text, nullable=True)

    @property
    def status_display(self):
        return dict(STAGE_STATUSES).get(self.status, self.status)

    @property
    def status_colour(self):
        return {
            'pending': 'warning',
            'loaded': 'primary',
            'delivered': 'success',
            'cancelled': 'secondary',
        }.get(self.status, 'light')

    @property
    def resource_summary(self):
        if self.stage_type == 'road':
            parts = []
            if self.driver:
                parts.append(self.driver.name)
            if self.vehicle:
                parts.append(self.vehicle.registration)
            return ' / '.join(parts) if parts else '—'
        else:
            parts = []
            if self.ferry_sailing:
                parts.append(self.ferry_sailing.vessel)
                parts.append(self.ferry_sailing.departure_dt.strftime('%d %b %H:%M'))
            if self.trailer:
                parts.append(f'Trailer {self.trailer.number}')
            return ' / '.join(parts) if parts else '—'

    def __repr__(self):
        return f'<Stage {self.consignment_id}/{self.sequence}>'
