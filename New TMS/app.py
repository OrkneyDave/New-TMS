from flask import Flask
from config import Config
from models import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)

    # Register blueprints
    from routes.main import bp as main_bp
    from routes.customers import bp as customers_bp
    from routes.resources import bp as resources_bp
    from routes.ferries import bp as ferries_bp
    from routes.consignments import bp as consignments_bp
    from routes.driver import bp as driver_bp
    from routes.imports import bp as imports_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(customers_bp, url_prefix='/customers')
    app.register_blueprint(resources_bp, url_prefix='/resources')
    app.register_blueprint(ferries_bp, url_prefix='/ferries')
    app.register_blueprint(consignments_bp, url_prefix='/consignments')
    app.register_blueprint(driver_bp, url_prefix='/driver')
    app.register_blueprint(imports_bp, url_prefix='/import')

    with app.app_context():
        db.create_all()
        _seed_reference_data()

    return app


def _seed_reference_data():
    """Populate islands, ports and ferry routes on first run."""
    from models import Island, Port, FerryRoute

    if Island.query.first():
        return  # already seeded

    islands_data = [
        ('Orkney Mainland', [('Kirkwall Ferry Terminal', True)]),
        ('Sanday',          [('Loth Ferry Terminal', True)]),
        ('Stronsay',        [('Whitehall Ferry Terminal', True)]),
        ('Eday',            [('Backaland Ferry Terminal', True)]),
    ]

    island_objs = {}
    port_objs   = {}

    for island_name, ports in islands_data:
        isle = Island(name=island_name)
        db.session.add(isle)
        db.session.flush()
        island_objs[island_name] = isle
        for port_name, _ in ports:
            port = Port(name=port_name, island_id=isle.id)
            db.session.add(port)
            db.session.flush()
            port_objs[port_name] = port

    routes_data = [
        ('Kirkwall → Stronsay',
         'Kirkwall Ferry Terminal', 'Whitehall Ferry Terminal'),
        ('Kirkwall → Sanday',
         'Kirkwall Ferry Terminal', 'Loth Ferry Terminal'),
        ('Kirkwall → Eday',
         'Kirkwall Ferry Terminal', 'Backaland Ferry Terminal'),
        ('Stronsay → Kirkwall',
         'Whitehall Ferry Terminal', 'Kirkwall Ferry Terminal'),
        ('Sanday → Kirkwall',
         'Loth Ferry Terminal', 'Kirkwall Ferry Terminal'),
        ('Eday → Kirkwall',
         'Backaland Ferry Terminal', 'Kirkwall Ferry Terminal'),
    ]

    for name, origin, dest in routes_data:
        r = FerryRoute(
            name=name,
            origin_port_id=port_objs[origin].id,
            dest_port_id=port_objs[dest].id,
        )
        db.session.add(r)

    db.session.commit()


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
