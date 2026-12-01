from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pathlib import Path
from pydantic import BaseModel
from sqlalchemy import create_engine, String, Integer, Numeric, Boolean, ForeignKey, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker, Session
import hashlib, hmac, base64, html as html_lib
from datetime import datetime
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./sif_mobile.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {"pool_pre_ping": True})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def verify_password(password: str, password_hash: str) -> bool:
    return hmac.compare_digest(hash_password(password), password_hash)

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(40), default="admin")
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sku: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    barcode: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    category: Mapped[str] = mapped_column(String(80), default="Accessories")
    product_type: Mapped[str] = mapped_column(String(40), default="accessory")
    cost: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    sale_price: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    reorder_level: Mapped[int] = mapped_column(Integer, default=0)
    imei_required: Mapped[bool] = mapped_column(Boolean, default=False)
    serial_required: Mapped[bool] = mapped_column(Boolean, default=False)
    warranty_months: Mapped[int] = mapped_column(Integer, default=0)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    wholesale_price: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    vip_price: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Device(Base):
    __tablename__ = "devices"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    imei1: Mapped[str | None] = mapped_column(String(80), unique=True, nullable=True)
    imei2: Mapped[str | None] = mapped_column(String(80), unique=True, nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)
    color: Mapped[str | None] = mapped_column(String(50), nullable=True)
    storage: Mapped[str | None] = mapped_column(String(50), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="in_stock")


class Sale(Base):
    __tablename__ = "sales"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    invoice_no: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), nullable=True)
    subtotal: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    discount: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    total: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    payment_method: Mapped[str] = mapped_column(String(30), default="cash")
    status: Mapped[str] = mapped_column(String(30), default="paid")
    vat_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    vat_rate: Mapped[float] = mapped_column(Numeric(5,2), default=0)
    vat_amount: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class SaleItem(Base):
    __tablename__ = "sale_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sale_id: Mapped[int] = mapped_column(ForeignKey("sales.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    total: Mapped[float] = mapped_column(Numeric(14,2), default=0)

class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(180), index=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    address: Mapped[str | None] = mapped_column(String(250), nullable=True)
    balance: Mapped[float] = mapped_column(Numeric(14,2), default=0)

class Repair(Base):
    __tablename__ = "repairs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ticket_no: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), nullable=True)
    device_name: Mapped[str] = mapped_column(String(180))
    imei_or_serial: Mapped[str | None] = mapped_column(String(120), nullable=True)
    problem: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(40), default="received")
    estimated_cost: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Supplier(Base):
    __tablename__ = "suppliers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(180), index=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    address: Mapped[str | None] = mapped_column(String(250), nullable=True)
    balance: Mapped[float] = mapped_column(Numeric(14,2), default=0)

class Purchase(Base):
    __tablename__ = "purchases"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    invoice_no: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id"), nullable=True)
    subtotal: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    vat_rate: Mapped[float] = mapped_column(Numeric(5,2), default=0)
    vat_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    total: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    payment_method: Mapped[str] = mapped_column(String(30), default="cash")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class PurchaseItem(Base):
    __tablename__ = "purchase_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("purchases.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_cost: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    total: Mapped[float] = mapped_column(Numeric(14,2), default=0)

class Expense(Base):
    __tablename__ = "expenses"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    description: Mapped[str] = mapped_column(String(250))
    amount: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class TopUpTransaction(Base):
    __tablename__ = "topup_transactions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    transaction_no: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    provider: Mapped[str] = mapped_column(String(80), index=True)
    service_type: Mapped[str] = mapped_column(String(50), default="telecom")
    customer_number: Mapped[str] = mapped_column(String(100), index=True)
    denomination: Mapped[str] = mapped_column(String(100), default="")
    cost: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    selling_price: Mapped[float] = mapped_column(Numeric(14,2), default=0)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    payment_method: Mapped[str] = mapped_column(String(30), default="cash")
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="completed")
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Setting(Base):
    __tablename__ = "settings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    value: Mapped[str] = mapped_column(String(500), default="")

class LoginIn(BaseModel):
    username: str
    password: str

class ProductIn(BaseModel):
    sku: str
    barcode: str | None = None
    name: str
    category: str = "Accessories"
    product_type: str = "accessory"
    cost: float = 0
    sale_price: float = 0
    quantity: int = 0
    reorder_level: int = 0
    imei_required: bool = False
    serial_required: bool = False
    warranty_months: int = 0
    image_url: str | None = None
    wholesale_price: float = 0
    vip_price: float = 0

class SaleItemIn(BaseModel):
    product_id: int
    quantity: int = 1
    unit_price: float | None = None

class SaleIn(BaseModel):
    customer_id: int | None = None
    discount: float = 0
    payment_method: str = "cash"
    vat_enabled: bool = False
    vat_rate: float = 0
    currency: str = "USD"
    items: list[SaleItemIn]

class SupplierIn(BaseModel):
    code: str
    name: str
    phone: str | None = None
    address: str | None = None

class PurchaseItemIn(BaseModel):
    product_id: int
    quantity: int = 1
    unit_cost: float | None = None

class PurchaseIn(BaseModel):
    supplier_id: int | None = None
    payment_method: str = "cash"
    vat_enabled: bool = False
    vat_rate: float = 0
    items: list[PurchaseItemIn]

class RepairIn(BaseModel):
    customer_id: int | None = None
    device_name: str
    imei_or_serial: str | None = None
    problem: str
    status: str = "received"
    estimated_cost: float = 0

class TopUpIn(BaseModel):
    provider: str
    service_type: str = "telecom"
    customer_number: str
    denomination: str = ""
    cost: float = 0
    selling_price: float = 0
    currency: str = "USD"
    payment_method: str = "cash"
    reference: str | None = None
    status: str = "completed"
    notes: str | None = None

class SettingIn(BaseModel):
    key: str
    value: str

class CustomerIn(BaseModel):
    code: str
    name: str
    phone: str | None = None
    address: str | None = None

app = FastAPI(title="SIF Mobile & Computer API", version="0.2.2")

@app.middleware("http")
async def no_cache(request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.endswith(".html"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    return response
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/", include_in_schema=False)
def web_app():
    return FileResponse(Path(__file__).resolve().parent.parent / "frontend" / "index.html")

def demo_product_image(name: str, category: str) -> str:
    # Professional lightweight product-card image, stored directly with the demo item.
    title = html_lib.escape(name[:28])
    cat = html_lib.escape(category[:18])
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="720" height="520" viewBox="0 0 720 520">
    <defs><linearGradient id="g" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#eef6ff"/><stop offset="1" stop-color="#d9e8f7"/></linearGradient></defs>
    <rect width="720" height="520" rx="30" fill="url(#g)"/>
    <circle cx="360" cy="210" r="120" fill="#ffffff" stroke="#c7d9ea" stroke-width="5"/>
    <rect x="300" y="120" width="120" height="180" rx="22" fill="#0a1d35"/>
    <rect x="312" y="135" width="96" height="140" rx="12" fill="#1a8df0"/>
    <circle cx="360" cy="286" r="7" fill="#ffffff"/>
    <text x="360" y="365" text-anchor="middle" font-family="Arial" font-size="28" font-weight="700" fill="#10213d">{title}</text>
    <text x="360" y="405" text-anchor="middle" font-family="Arial" font-size="18" fill="#718198">{cat}</text>
    <text x="360" y="450" text-anchor="middle" font-family="Arial" font-size="15" font-weight="700" fill="#148bf0">SIF MOBILE &amp; COMPUTER</text>
    </svg>"""
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")

def seed_demo_catalog(db):
    if db.query(Product).count() > 0:
        return
    items = [
        ("IPH15P256","iPhone 15 Pro 256GB","MOBILE","mobile",900,1100,990,950,7,"352099150001"),
        ("IPH15PM256","iPhone 15 Pro Max 256GB","MOBILE","mobile",1050,1290,1160,1120,5,"352099150002"),
        ("S24U256","Samsung Galaxy S24 Ultra 256GB","MOBILE","mobile",760,950,850,820,6,"352099150003"),
        ("A55-256","Samsung Galaxy A55 256GB","MOBILE","mobile",285,360,325,310,12,"352099150004"),
        ("REDMI13P","Xiaomi Redmi Note 13 Pro","MOBILE","mobile",210,285,255,240,10,"352099150005"),
        ("MBA-M2-512","MacBook Air M2 512GB","COMPUTERS","computer",980,1250,1120,1080,4,"MBA2026001"),
        ("DELL-I5-16","Dell Latitude i5 16GB","COMPUTERS","computer",520,690,620,590,5,"DELL2026002"),
        ("HP-I7-16","HP ProBook i7 16GB","COMPUTERS","computer",610,790,710,680,3,"HP2026003"),
        ("LEN-I5-16","Lenovo ThinkPad i5 16GB","COMPUTERS","computer",550,720,650,620,6,"LEN2026004"),
        ("ASUS-I7-16","ASUS VivoBook i7 16GB","COMPUTERS","computer",590,770,690,660,4,"ASUS2026005"),
        ("USBC-1M","USB-C Cable 1m","ACCESSORIES","accessory",4,10,8,7,35,"ACC10001"),
        ("20W-CHG","20W Fast Charger","ACCESSORIES","accessory",7,18,15,13,28,"ACC10002"),
        ("65W-CHG","65W Laptop USB-C Charger","ACCESSORIES","accessory",18,39,33,29,15,"ACC10003"),
        ("AIRPODS2","AirPods 2","ACCESSORIES","accessory",85,125,110,102,8,"ACC10004"),
        ("AIRPODS-P2","AirPods Pro 2","ACCESSORIES","accessory",170,235,210,195,6,"ACC10005"),
        ("BT-MOUSE","Bluetooth Wireless Mouse","ACCESSORIES","accessory",8,20,17,15,22,"ACC10006"),
        ("KB-WL","Wireless Keyboard","ACCESSORIES","accessory",12,29,25,22,16,"ACC10007"),
        ("PHONE-CASE","Premium Phone Case","ACCESSORIES","accessory",5,15,12,10,40,"ACC10008"),
    ]
    for sku,name,cat,ptype,cost,retail,wholesale,vip,qty,barcode in items:
        db.add(Product(
            sku=sku, name=name, category=cat.title(), product_type=ptype,
            cost=cost, sale_price=retail, wholesale_price=wholesale, vip_price=vip,
            quantity=qty, reorder_level=3, barcode=barcode,
            warranty_months=12 if ptype in ("mobile","computer") else 0,
            image_url=demo_product_image(name, cat.title())
        ))
    db.commit()

@app.on_event("startup")
def startup():
    Base.metadata.create_all(engine)
    # Lightweight SQLite migration for existing SIF test databases.
    if DATABASE_URL.startswith("sqlite"):
        from sqlalchemy import text as sql_text
        with engine.begin() as conn:
            cols = {r[1] for r in conn.execute(sql_text("PRAGMA table_info(products)")).fetchall()}
            additions = {
                "image_url": "ALTER TABLE products ADD COLUMN image_url VARCHAR(500)",
                "wholesale_price": "ALTER TABLE products ADD COLUMN wholesale_price NUMERIC(14,2) DEFAULT 0",
                "vip_price": "ALTER TABLE products ADD COLUMN vip_price NUMERIC(14,2) DEFAULT 0",
            }
            for name, stmt in additions.items():
                if name not in cols:
                    conn.execute(sql_text(stmt))
            sale_cols = {r[1] for r in conn.execute(sql_text("PRAGMA table_info(sales)")).fetchall()}
            sale_add = {
                "vat_enabled": "ALTER TABLE sales ADD COLUMN vat_enabled BOOLEAN DEFAULT 0",
                "vat_rate": "ALTER TABLE sales ADD COLUMN vat_rate NUMERIC(5,2) DEFAULT 0",
                "vat_amount": "ALTER TABLE sales ADD COLUMN vat_amount NUMERIC(14,2) DEFAULT 0",
                "currency": "ALTER TABLE sales ADD COLUMN currency VARCHAR(10) DEFAULT 'USD'",
            }
            for name, stmt in sale_add.items():
                if name not in sale_cols:
                    conn.execute(sql_text(stmt))
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.username == "admin").first():
            db.add(User(username="admin", password_hash=hash_password("admin"), role="admin"))
            db.commit()
        # Load demo catalog on a fresh local database.
        seed_demo_catalog(db)
    finally:
        db.close()

def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/api/products/{product_id}")
def product_detail(product_id: int, db: Session = Depends(db_session)):
    p = db.query(Product).filter(Product.id == product_id, Product.active == True).first()
    if not p:
        raise HTTPException(404, "Product not found")
    return {"id":p.id,"sku":p.sku,"barcode":p.barcode,"name":p.name,"cost":float(p.cost),
            "sale_price":float(p.sale_price),"quantity":p.quantity,"reorder_level":p.reorder_level,
            "imei_required":p.imei_required,"serial_required":p.serial_required,
            "image_url":p.image_url,"wholesale_price":float(p.wholesale_price),"vip_price":float(p.vip_price)}

@app.post("/api/sales")
def create_sale(data: SaleIn, db: Session = Depends(db_session)):
    if not data.items:
        raise HTTPException(400, "Sale must contain at least one item")
    subtotal = 0.0
    checked = []
    for item in data.items:
        if item.quantity <= 0:
            raise HTTPException(400, "Quantity must be greater than zero")
        p = db.query(Product).filter(Product.id == item.product_id, Product.active == True).first()
        if not p:
            raise HTTPException(404, f"Product {item.product_id} not found")
        if p.quantity < item.quantity:
            raise HTTPException(400, f"Insufficient stock for {p.name}. Available: {p.quantity}")
        price = float(p.sale_price) if item.unit_price is None else float(item.unit_price)
        line_total = price * item.quantity
        subtotal += line_total
        checked.append((p, item.quantity, price, line_total))
    net = max(0.0, subtotal - float(data.discount))
    vat_amount = round(net * (float(data.vat_rate) / 100.0), 2) if data.vat_enabled else 0.0
    total = round(net + vat_amount, 2)
    next_no = db.query(func.count(Sale.id)).scalar() + 1
    invoice_no = f"INV-{next_no:05d}"
    sale = Sale(invoice_no=invoice_no, customer_id=data.customer_id, subtotal=subtotal,
                discount=float(data.discount), total=total, payment_method=data.payment_method,
                vat_enabled=data.vat_enabled, vat_rate=float(data.vat_rate) if data.vat_enabled else 0,
                vat_amount=vat_amount, currency=data.currency)
    db.add(sale)
    db.flush()
    for p, qty, price, line_total in checked:
        p.quantity -= qty
        db.add(SaleItem(sale_id=sale.id, product_id=p.id, quantity=qty,
                        unit_price=price, total=line_total))
    db.commit()
    return {"success":True,"id":sale.id,"invoice_no":sale.invoice_no,"subtotal":subtotal,
            "discount":float(data.discount),"vat":vat_amount,"vat_rate":float(sale.vat_rate),"total":total}

@app.get("/api/sales")
def list_sales(db: Session = Depends(db_session)):
    rows = db.query(Sale).order_by(Sale.id.desc()).limit(100).all()
    return [{"id":s.id,"invoice_no":s.invoice_no,"customer_id":s.customer_id,
             "customer_name":(db.query(Customer).filter(Customer.id==s.customer_id).first().name if s.customer_id and db.query(Customer).filter(Customer.id==s.customer_id).first() else "Walk-in Customer"),
             "subtotal":float(s.subtotal),"discount":float(s.discount),"total":float(s.total),
             "payment_method":s.payment_method,"status":s.status,"vat_enabled":s.vat_enabled,
             "vat_rate":float(s.vat_rate),"vat_amount":float(s.vat_amount),
             "created_at":s.created_at.isoformat()} for s in rows]


@app.put("/api/products/{product_id}")
def update_product(product_id: int, data: ProductIn, db: Session = Depends(db_session)):
    p = db.query(Product).filter(Product.id == product_id, Product.active == True).first()
    if not p:
        raise HTTPException(404, "Product not found")
    duplicate = db.query(Product).filter(Product.sku == data.sku, Product.id != product_id).first()
    if duplicate:
        raise HTTPException(409, "SKU already exists")
    if data.barcode:
        duplicate_barcode = db.query(Product).filter(Product.barcode == data.barcode, Product.id != product_id).first()
        if duplicate_barcode:
            raise HTTPException(409, "Barcode already exists")
    for key, value in data.model_dump().items():
        setattr(p, key, value)
    db.commit()
    return {"success": True, "id": p.id}

@app.delete("/api/products/{product_id}")
def delete_product(product_id: int, db: Session = Depends(db_session)):
    p = db.query(Product).filter(Product.id == product_id, Product.active == True).first()
    if not p:
        raise HTTPException(404, "Product not found")
    p.active = False
    db.commit()
    return {"success": True}

@app.get("/api/price-check")
def price_check(q: str = "", customer_type: str = "retail", db: Session = Depends(db_session)):
    rows = db.query(Product).filter(Product.active == True).all()
    ql = q.strip().lower()
    if ql:
        rows = [p for p in rows if ql in (p.name or "").lower() or ql in (p.sku or "").lower() or ql in (p.barcode or "").lower()]
    rate = float((db.query(Setting).filter(Setting.key=="usd_lbp").first().value) if db.query(Setting).filter(Setting.key=="usd_lbp").first() else 89500)
    out=[]
    for p in rows:
        if customer_type == "wholesale": label,price = "Wholesale",float(p.wholesale_price)
        elif customer_type == "vip": label,price = "VIP",float(p.vip_price)
        else: label,price = "Retail",float(p.sale_price)
        out.append({"id":p.id,"name":p.name,"sku":p.sku,"barcode":p.barcode,"stock":p.quantity,"image_url":p.image_url,"selected_type":label,"customer_price":price,"customer_price_lbp":round(price*rate),"usd_lbp":rate})
    return out

@app.post("/api/stock/adjust")
def adjust_stock(product_id: int, quantity: int, db: Session = Depends(db_session)):
    p = db.query(Product).filter(Product.id == product_id, Product.active == True).first()
    if not p:
        raise HTTPException(404, "Product not found")
    new_qty = p.quantity + quantity
    if new_qty < 0:
        raise HTTPException(400, "Stock cannot become negative")
    p.quantity = new_qty
    db.commit()
    return {"success":True,"product_id":p.id,"quantity":p.quantity}

@app.get("/api/suppliers")
def list_suppliers(db: Session = Depends(db_session)):
    return [{"id":s.id,"code":s.code,"name":s.name,"phone":s.phone,"address":s.address,"balance":float(s.balance)} for s in db.query(Supplier).order_by(Supplier.id.desc()).all()]

@app.post("/api/suppliers")
def create_supplier(data: SupplierIn, db: Session = Depends(db_session)):
    s=Supplier(**data.model_dump()); db.add(s); db.commit(); db.refresh(s); return {"id":s.id,"code":s.code,"name":s.name,"phone":s.phone,"address":s.address,"balance":float(s.balance)}

@app.get("/api/purchases")
def list_purchases(db: Session = Depends(db_session)):
    return [{"id":p.id,"invoice_no":p.invoice_no,"supplier_id":p.supplier_id,"subtotal":float(p.subtotal),"vat_enabled":p.vat_enabled,"vat_rate":float(p.vat_rate),"total":float(p.total),"payment_method":p.payment_method,"created_at":p.created_at.isoformat()} for p in db.query(Purchase).order_by(Purchase.id.desc()).all()]

@app.post("/api/purchases")
def create_purchase(data: PurchaseIn, db: Session = Depends(db_session)):
    if not data.items: raise HTTPException(400,"Purchase must contain at least one item")
    sub=0.0; checked=[]
    for item in data.items:
        p=db.query(Product).filter(Product.id==item.product_id,Product.active==True).first()
        if not p: raise HTTPException(404,f"Product {item.product_id} not found")
        if item.quantity<=0: raise HTTPException(400,"Quantity must be greater than zero")
        cost=float(item.unit_cost if item.unit_cost is not None else p.cost); total=cost*item.quantity; sub+=total; checked.append((p,item.quantity,cost,total))
    vat=round(sub*(data.vat_rate/100),2) if data.vat_enabled else 0.0; total=round(sub+vat,2)
    inv=f"PUR-{db.query(Purchase).count()+1:05d}"; pur=Purchase(invoice_no=inv,supplier_id=data.supplier_id,subtotal=sub,vat_enabled=data.vat_enabled,vat_rate=data.vat_rate if data.vat_enabled else 0,total=total,payment_method=data.payment_method); db.add(pur); db.flush()
    for p,qty,cost,ln in checked:
        p.quantity += qty; p.cost=cost; db.add(PurchaseItem(purchase_id=pur.id,product_id=p.id,quantity=qty,unit_cost=cost,total=ln))
    if data.supplier_id:
        sup=db.query(Supplier).filter(Supplier.id==data.supplier_id).first()
        if sup and data.payment_method=="account": sup.balance=float(sup.balance)+total
    db.commit(); return {"id":pur.id,"invoice_no":inv,"subtotal":sub,"vat":vat,"total":total}

@app.get("/api/topups")
def list_topups(db: Session = Depends(db_session)):
    rows = db.query(TopUpTransaction).order_by(TopUpTransaction.id.desc()).limit(500).all()
    return [{"id":r.id,"transaction_no":r.transaction_no,"provider":r.provider,
             "service_type":r.service_type,"customer_number":r.customer_number,
             "denomination":r.denomination,"cost":float(r.cost),
             "selling_price":float(r.selling_price),"profit":round(float(r.selling_price)-float(r.cost),2),
             "currency":r.currency,"payment_method":r.payment_method,"reference":r.reference,
             "status":r.status,"notes":r.notes,"created_at":r.created_at.isoformat()} for r in rows]

@app.post("/api/topups")
def create_topup(data: TopUpIn, db: Session = Depends(db_session)):
    if not data.provider.strip() or not data.customer_number.strip():
        raise HTTPException(400, "Provider and customer/account number are required")
    if data.cost < 0 or data.selling_price < 0:
        raise HTTPException(400, "Amounts cannot be negative")
    if data.currency not in ("USD", "LBP"):
        raise HTTPException(400, "Currency must be USD or LBP")
    if data.status not in ("completed", "pending", "failed"):
        raise HTTPException(400, "Invalid transaction status")
    next_no = db.query(func.count(TopUpTransaction.id)).scalar() + 1
    row = TopUpTransaction(transaction_no=f"TOP-{next_no:06d}", **data.model_dump())
    db.add(row); db.commit(); db.refresh(row)
    return {"success": True, "id": row.id, "transaction_no": row.transaction_no,
            "profit": round(float(row.selling_price)-float(row.cost),2)}

@app.get("/api/repairs")
def list_repairs(db: Session = Depends(db_session)):
    return [{"id":r.id,"ticket_no":r.ticket_no,"customer_id":r.customer_id,"device_name":r.device_name,"imei_or_serial":r.imei_or_serial,"problem":r.problem,"status":r.status,"estimated_cost":float(r.estimated_cost),"created_at":r.created_at.isoformat()} for r in db.query(Repair).order_by(Repair.id.desc()).all()]

@app.post("/api/repairs")
def create_repair(data: RepairIn, db: Session = Depends(db_session)):
    ticket=f"REP-{db.query(Repair).count()+1:05d}"; r=Repair(ticket_no=ticket,**data.model_dump()); db.add(r); db.commit(); db.refresh(r); return {"id":r.id,"ticket_no":ticket,"status":r.status}

@app.put("/api/repairs/{repair_id}")
def update_repair(repair_id:int,data:RepairIn,db:Session=Depends(db_session)):
    r=db.query(Repair).filter(Repair.id==repair_id).first();
    if not r: raise HTTPException(404,"Repair not found")
    for k,v in data.model_dump().items(): setattr(r,k,v)
    db.commit(); return {"ok":True}

@app.get("/api/settings")
def get_settings(db:Session=Depends(db_session)):
    vals={s.key:s.value for s in db.query(Setting).all()}
    vals.setdefault("company_name","SIF Mobile & Computer"); vals.setdefault("usd_lbp","89500"); vals.setdefault("vat_rate","11"); vals.setdefault("vat_enabled","true"); vals.setdefault("invoice_prefix","INV-")
    return vals

@app.post("/api/settings")
def set_setting(data:SettingIn,db:Session=Depends(db_session)):
    s=db.query(Setting).filter(Setting.key==data.key).first()
    if not s: s=Setting(key=data.key,value=data.value); db.add(s)
    else: s.value=data.value
    db.commit(); return {"ok":True}

@app.get("/api/reports/summary")
def report_summary(db:Session=Depends(db_session)):
    return {"products":db.query(Product).filter(Product.active==True).count(),"customers":db.query(Customer).count(),"suppliers":db.query(Supplier).count(),"sales":db.query(Sale).count(),"purchases":db.query(Purchase).count(),"repairs":db.query(Repair).count(),"sales_total":float(db.query(func.coalesce(func.sum(Sale.total),0)).scalar() or 0),"purchase_total":float(db.query(func.coalesce(func.sum(Purchase.total),0)).scalar() or 0)}

@app.get("/api/health")
def health():
    return {"status":"ok","service":"SIF Mobile & Computer API"}

@app.post("/api/login")
def login(data: LoginIn, db: Session = Depends(db_session)):
    user = db.query(User).filter(User.username == data.username, User.active == True).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return {"success": True, "user": {"id":user.id,"username":user.username,"role":user.role}}

@app.get("/api/dashboard")
def dashboard(db: Session = Depends(db_session)):
    return {
        "total_products": db.query(Product).filter(Product.active == True).count(),
        "total_customers": db.query(Customer).count(),
        "total_repairs": db.query(Repair).count(),
        "low_stock": db.query(Product).filter(Product.active == True, Product.quantity <= Product.reorder_level).count()
    }

@app.get("/api/products")
def products(db: Session = Depends(db_session)):
    rows = db.query(Product).filter(Product.active == True).order_by(Product.id.desc()).all()
    return [{"id":p.id,"sku":p.sku,"barcode":p.barcode,"name":p.name,"category":p.category,
             "product_type":p.product_type,"cost":float(p.cost),"sale_price":float(p.sale_price),
             "quantity":p.quantity,"reorder_level":p.reorder_level,
             "imei_required":p.imei_required,"serial_required":p.serial_required,
             "warranty_months":p.warranty_months,"image_url":p.image_url,
             "wholesale_price":float(p.wholesale_price),"vip_price":float(p.vip_price)} for p in rows]

@app.post("/api/products")
def create_product(data: ProductIn, db: Session = Depends(db_session)):
    if db.query(Product).filter(Product.sku == data.sku).first():
        raise HTTPException(409, "SKU already exists")
    if data.barcode and db.query(Product).filter(Product.barcode == data.barcode).first():
        raise HTTPException(409, "Barcode already exists")
    p = Product(**data.model_dump())
    db.add(p); db.commit(); db.refresh(p)
    return {"success":True,"id":p.id}

@app.get("/api/customers")
def customers(db: Session = Depends(db_session)):
    rows = db.query(Customer).order_by(Customer.id.desc()).all()
    return [{"id":c.id,"code":c.code,"name":c.name,"phone":c.phone,"address":c.address,"balance":float(c.balance)} for c in rows]

@app.post("/api/customers")
def create_customer(data: CustomerIn, db: Session = Depends(db_session)):
    if db.query(Customer).filter(Customer.code == data.code).first():
        raise HTTPException(409, "Customer code already exists")
    c = Customer(**data.model_dump())
    db.add(c); db.commit(); db.refresh(c)
    return {"success":True,"id":c.id}

@app.get("/api/repairs")
def repairs(db: Session = Depends(db_session)):
    rows = db.query(Repair).order_by(Repair.id.desc()).all()
    return [{"id":r.id,"ticket_no":r.ticket_no,"customer_id":r.customer_id,"device_name":r.device_name,
             "imei_or_serial":r.imei_or_serial,"problem":r.problem,"status":r.status,
             "estimated_cost":float(r.estimated_cost),"created_at":r.created_at.isoformat()} for r in rows]
