from datetime import timedelta
from decimal import Decimal
import os
from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User, WishlistItem
from categories.models import Category
from orders.models import Order, OrderItem, OrderStatusHistory
from products.models import Product
from reviews.models import Review


class Command(BaseCommand):
    help = "Seed realistic categories, products, users, reviews, and sample orders for Novara."

    def handle(self, *args, **options):
        self.stdout.write("Seeding Novara database...")

        # 1. Users (Admin + Demo Customers)
        admin_user, created = User.objects.get_or_create(
            email="admin@novara.shop",
            defaults={
                "full_name": "Novara Admin",
                "phone": "+91 98000 00001",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password("Admin@12345")
            admin_user.save()

        demo_customers = [
            ("ananya.rao@example.com", "Ananya Rao", "+91 98450 11223", "14 Indiranagar 100ft Rd", "Bengaluru", "Karnataka", "560038"),
            ("kabir.mehta@example.com", "Kabir Mehta", "+91 98201 44556", "28 Linking Road, Bandra West", "Mumbai", "Maharashtra", "400050"),
            ("priya.sharma@example.com", "Priya Sharma", "+91 98111 77889", "72 Khan Market, Block B", "New Delhi", "Delhi", "110003"),
        ]
        customers = []
        for email, name, phone, addr, city, state, pin in demo_customers:
            u, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "full_name": name,
                    "phone": phone,
                    "role": User.Role.CUSTOMER,
                    "default_address": addr,
                    "default_city": city,
                    "default_state": state,
                    "default_postal_code": pin,
                    "default_country": "India",
                },
            )
            if created:
                u.set_password("Customer@123")
                u.save()
            customers.append(u)

        # 2. Categories (6 required categories)
        category_specs = [
            ("Electronics", "bi-headphones", "Audio, wearables, and thoughtfully engineered everyday tech."),
            ("Fashion", "bi-bag-heart", "Minimalist footwear, knitwear, and timeless wardrobe staples."),
            ("Home & Kitchen", "bi-house-heart", "Modern appliances, lighting, and warm living essentials."),
            ("Beauty", "bi-droplet", "Gentle, science-backed skincare crafted for everyday radiance."),
            ("Books", "bi-book", "Curated design monographs, journals, and inspiring reads."),
            ("Accessories", "bi-sunglasses", "Refined carry goods, eyewear, and everyday finishing touches."),
        ]
        categories = {}
        for name, icon, desc in category_specs:
            cat, _ = Category.objects.update_or_create(
                name=name,
                defaults={"icon": icon, "description": desc},
            )
            categories[name] = cat

        # 3. Products (12 curated products with local studio photography)
        img_dir = settings.BASE_DIR / "static" / "images" / "products"
        product_specs = [
            {
                "name": "AeroQuiet Pro Wireless Headphones",
                "sku": "NVR-EL-101",
                "category": "Electronics",
                "price": Decimal("14999.00"),
                "discounted_price": Decimal("11999.00"),
                "stock_quantity": 24,
                "image_file": "headphones.jpg",
                "short_description": "Active noise-cancelling over-ear headphones with 40-hour battery life.",
                "description": (
                    "Engineered with custom 40mm drivers and hybrid active noise cancellation, "
                    "AeroQuiet Pro delivers studio-grade clarity in an ultralight brushed aluminum frame. "
                    "Enjoy plush memory-foam ear cushions, multipoint Bluetooth 5.3, and fast USB-C charging."
                ),
                "specifications": {
                    "Driver Size": "40mm Neodymium",
                    "Battery Life": "Up to 40 hours (ANC on)",
                    "Connectivity": "Bluetooth 5.3 / 3.5mm Aux",
                    "Weight": "248 g",
                    "Warranty": "1 Year Manufacturer Warranty",
                },
                "is_featured": True,
                "is_bestseller": True,
                "sales_count": 48,
            },
            {
                "name": "PulseLite Aluminum Smartwatch",
                "sku": "NVR-EL-102",
                "category": "Electronics",
                "price": Decimal("8999.00"),
                "discounted_price": Decimal("6999.00"),
                "stock_quantity": 8,  # Low stock alert demo
                "image_file": "smartwatch.jpg",
                "short_description": "Minimalist AMOLED smartwatch with sleep, SpO2, and GPS tracking.",
                "description": (
                    "Stay connected effortlessly with the PulseLite Smartwatch. Built around a vibrant "
                    "edge-to-edge display and lightweight silver aluminum case, it tracks heart rate, "
                    "workouts, sleep stages, and smart notifications for up to 10 days on a single charge."
                ),
                "specifications": {
                    "Display": "1.75\" AMOLED (60Hz)",
                    "Water Resistance": "5 ATM",
                    "Battery Life": "Up to 10 days",
                    "Strap": "Soft Slate-Blue Silicone (22mm)",
                },
                "is_featured": True,
                "is_bestseller": True,
                "sales_count": 62,
            },
            {
                "name": "Strata Minimal White Leather Sneakers",
                "sku": "NVR-FA-201",
                "category": "Fashion",
                "price": Decimal("5499.00"),
                "discounted_price": Decimal("4299.00"),
                "stock_quantity": 32,
                "image_file": "sneakers.jpg",
                "short_description": "Full-grain leather low-top sneakers with suede heel tab and cushioned sole.",
                "description": (
                    "A timeless everyday silhouette crafted from supple Italian full-grain leather with "
                    "subtle cool grey suede detailing. Breathable cotton lining and an ergonomic rubber "
                    "cupsole keep you comfortable from morning commute to evening plans."
                ),
                "specifications": {
                    "Upper Material": "Full-Grain Leather & Suede",
                    "Sole": "Stitched Natural Rubber Cupsole",
                    "Fit": "True to Size",
                    "Care": "Wipe with soft damp cloth",
                },
                "is_featured": True,
                "is_bestseller": True,
                "sales_count": 55,
            },
            {
                "name": "Nordic Merino Wool Crewneck Sweater",
                "sku": "NVR-FA-202",
                "category": "Fashion",
                "price": Decimal("4799.00"),
                "discounted_price": None,
                "stock_quantity": 18,
                "image_file": "sweater.jpg",
                "short_description": "Breathable 100% extra-fine merino knit in deep slate navy.",
                "description": (
                    "Spun from responsibly sourced extra-fine merino wool, this refined crewneck offers "
                    "lightweight warmth without bulk. Designed with ribbed cuffs, a clean tailored drape, "
                    "and natural odor resistance for effortless layering."
                ),
                "specifications": {
                    "Fabric": "100% Extra-Fine Merino Wool",
                    "Color": "Deep Slate Navy",
                    "Fit": "Modern Regular Fit",
                    "Wash Care": "Hand wash cold, lay flat to dry",
                },
                "is_featured": True,
                "is_bestseller": False,
                "sales_count": 21,
            },
            {
                "name": "Artisan Electric Gooseneck Kettle",
                "sku": "NVR-HK-301",
                "category": "Home & Kitchen",
                "price": Decimal("4299.00"),
                "discounted_price": Decimal("3499.00"),
                "stock_quantity": 19,
                "image_file": "kettle.jpg",
                "short_description": "Precision pour-over kettle with matte white body and oak wood handle.",
                "description": (
                    "Brew café-quality pour-over coffee and loose-leaf teas at home. Featuring a precision "
                    "gooseneck spout for steady flow control, rapid 1200W heating, auto shut-off protection, "
                    "and an ergonomic solid light-oak handle."
                ),
                "specifications": {
                    "Capacity": "0.9 Litres",
                    "Power": "1200W Fast Boil",
                    "Body": "304 Stainless Steel (Matte White)",
                    "Handle": "Natural Light Oak",
                },
                "is_featured": True,
                "is_bestseller": True,
                "sales_count": 37,
            },
            {
                "name": "Solis Cordless Ceramic Desk Lamp",
                "sku": "NVR-HK-302",
                "category": "Home & Kitchen",
                "price": Decimal("3899.00"),
                "discounted_price": Decimal("2999.00"),
                "stock_quantity": 6,  # Low stock alert
                "image_file": "lamp.jpg",
                "short_description": "Scandinavian matte ceramic touch-dimmable rechargeable lamp.",
                "description": (
                    "Bring warm, glare-free ambience to your desk, nightstand, or reading nook. "
                    "Crafted from matte white ceramic and brushed brass, the Solis lamp features three "
                    "touch-dimmable brightness levels and USB-C cordless portability."
                ),
                "specifications": {
                    "Lighting": "Warm LED 2700K (3 Levels)",
                    "Battery": "Up to 18 hours cordless",
                    "Materials": "Porcelain Ceramic & Brushed Brass",
                    "Charging": "USB-C Cable Included",
                },
                "is_featured": True,
                "is_bestseller": False,
                "sales_count": 19,
            },
            {
                "name": "HydraPure Hyaluronic Glow Serum",
                "sku": "NVR-BT-401",
                "category": "Beauty",
                "price": Decimal("1899.00"),
                "discounted_price": Decimal("1499.00"),
                "stock_quantity": 45,
                "image_file": "serum.jpg",
                "short_description": "Multi-molecular hyaluronic acid & B5 serum for deep hydration.",
                "description": (
                    "Formulated without fragrance or harsh alcohols, HydraPure combines three weights "
                    "of hyaluronic acid with vitamin B5 to plump, soothe, and lock in lasting moisture. "
                    "Absorbs smoothly under sunscreen and daily moisturizer."
                ),
                "specifications": {
                    "Volume": "30 ml",
                    "Skin Type": "All Skin Types (Sensitive Safe)",
                    "Key Actives": "Hyaluronic Acid 2%, Vitamin B5",
                    "Testing": "Dermatologically Tested, Cruelty-Free",
                },
                "is_featured": True,
                "is_bestseller": False,
                "sales_count": 41,
            },
            {
                "name": "CloudSilk Ceramide Face Cream",
                "sku": "NVR-BT-402",
                "category": "Beauty",
                "price": Decimal("2199.00"),
                "discounted_price": None,
                "stock_quantity": 28,
                "image_file": "moisturizer.jpg",
                "short_description": "Whipped barrier-repair moisturizer with ceramides and squalane.",
                "description": (
                    "A rich yet featherlight daily cream that restores skin barrier resilience. "
                    "Infused with five bio-identical ceramides, plant squalane, and niacinamide for "
                    "a soft, hydrated, satin finish from morning to night."
                ),
                "specifications": {
                    "Volume": "50 ml Porcelain Jar",
                    "Key Actives": "5x Ceramides, Squalane, Niacinamide",
                    "Finish": "Dewy Non-Greasy",
                },
                "is_featured": False,
                "is_bestseller": False,
                "sales_count": 24,
            },
            {
                "name": "Modern Design Monograph Trio",
                "sku": "NVR-BK-501",
                "category": "Books",
                "price": Decimal("3499.00"),
                "discounted_price": Decimal("2699.00"),
                "stock_quantity": 16,
                "image_file": "books.jpg",
                "short_description": "Curated set of three linen-bound hardcover books on architecture & craft.",
                "description": (
                    "An inspiring centerpiece for your bookshelf or coffee table. Printed on heavyweight "
                    "archival matte paper and bound in tactile cream, sky blue, and deep navy linen covers, "
                    "exploring minimalist industrial design, light-filled spaces, and modern craft."
                ),
                "specifications": {
                    "Format": "3 Linen Hardcover Volumes",
                    "Pages": "720 Total Pages",
                    "Paper": "150 GSM Archival Matte",
                    "Dimensions": "24 × 19 cm each",
                },
                "is_featured": True,
                "is_bestseller": False,
                "sales_count": 15,
            },
            {
                "name": "Linen Hardcover Studio Journal",
                "sku": "NVR-BK-502",
                "category": "Books",
                "price": Decimal("1299.00"),
                "discounted_price": Decimal("999.00"),
                "stock_quantity": 0,  # Out-of-stock demo item
                "image_file": "journal.jpg",
                "short_description": "Lay-flat dotted journal with fountain-pen-friendly 120 GSM cream pages.",
                "description": (
                    "Designed for thinkers, designers, and everyday writers. Thread-sewn binding allows "
                    "every page to open completely flat, while 120 GSM acid-free ivory sheets prevent "
                    "bleed-through from fountain pens and fineliners."
                ),
                "specifications": {
                    "Pages": "192 Numbered Dotted Pages",
                    "Paper Weight": "120 GSM Ivory",
                    "Binding": "Smyth-Sewn Lay-Flat",
                    "Cover": "Woven Linen Hardcover",
                },
                "is_featured": False,
                "is_bestseller": False,
                "sales_count": 31,
            },
            {
                "name": "Canvas & Tan Leather Everyday Tote",
                "sku": "NVR-AC-601",
                "category": "Accessories",
                "price": Decimal("3999.00"),
                "discounted_price": Decimal("3199.00"),
                "stock_quantity": 22,
                "image_file": "tote.jpg",
                "short_description": "Structured cream canvas carryall with padded 15-inch laptop sleeve.",
                "description": (
                    "Effortlessly transition from studio to weekend market with our structured tote. "
                    "Made from water-resistant heavyweight cotton canvas trimmed with full-grain vegetable-tanned "
                    "leather straps, interior organizer pockets, and a magnetic brass clasp."
                ),
                "specifications": {
                    "Dimensions": "38 × 32 × 14 cm",
                    "Laptop Fit": "Up to 15-inch padded sleeve",
                    "Material": "18oz Cotton Canvas & Tan Leather",
                    "Closure": "Magnetic Snap + Inner Zip Pocket",
                },
                "is_featured": False,
                "is_bestseller": False,
                "sales_count": 29,
            },
            {
                "name": "Polarized Acetate Classic Sunglasses",
                "sku": "NVR-AC-602",
                "category": "Accessories",
                "price": Decimal("2799.00"),
                "discounted_price": None,
                "stock_quantity": 7,  # Low stock alert
                "image_file": "sunglasses.jpg",
                "short_description": "UV400 polarized square sunglasses in hand-finished matte navy acetate.",
                "description": (
                    "Precision-milled from plant-based Italian acetate with five-barrel stainless steel hinges. "
                    "Blue-grey polarized lenses eliminate harsh glare and provide full UVA/UVB protection. "
                    "Ships with a protective hard case and microfiber cloth."
                ),
                "specifications": {
                    "Frame": "Hand-Finished Matte Navy Acetate",
                    "Lenses": "UV400 Polarized Polycarbonate",
                    "Lens Width": "52 mm / Bridge 19 mm",
                    "Includes": "Hard Case & Cleaning Cloth",
                },
                "is_featured": False,
                "is_bestseller": False,
                "sales_count": 18,
            },
        ]

        products = {}
        for spec in product_specs:
            data = spec.copy()
            img_name = data.pop("image_file")
            cat_name = data.pop("category")
            data["category"] = categories[cat_name]
            prod, created = Product.objects.update_or_create(
                sku=data["sku"],
                defaults=data,
            )
            img_path = img_dir / img_name
            if getattr(settings, "USE_VERCEL_DEMO_SQLITE", False):
                # On serverless demo deployments, reference bundled static images directly
                # via the /media/ -> static/images/ fallback to keep cold starts fast.
                if prod.image.name != f"products/{img_name}":
                    prod.image.name = f"products/{img_name}"
                    prod.save(update_fields=["image"])
            elif img_path.exists() and (not prod.image or not os.path.exists(prod.image.path)):
                with open(img_path, "rb") as f:
                    prod.image.save(img_name, File(f), save=True)
            products[prod.sku] = prod

        # 4. Seed Customer Reviews
        sample_reviews = [
            ("NVR-EL-101", customers[0], 5, "Incredible clarity and comfort", "Noise cancellation completely hushed my daily commute. Battery easily lasted the entire week."),
            ("NVR-EL-101", customers[1], 5, "Worth every rupee", "Build quality feels genuinely flagship. Minimalist design looks great on my desk."),
            ("NVR-EL-102", customers[1], 5, "Crisp display and featherlight", "Love the clean light watch face and slate strap. Step and sleep tracking have been super accurate."),
            ("NVR-FA-201", customers[2], 5, "Most comfortable white sneakers", "Zero break-in needed. Pairs effortlessly with chinos, denim, and dresses."),
            ("NVR-HK-301", customers[0], 5, "Pour-over game upgraded", "Steady gooseneck stream and the oak handle stays completely cool. Looks stunning on the counter."),
            ("NVR-BT-401", customers[2], 4, "Noticeable glow within days", "Super hydrating without any stickiness. Fragrance-free formula works beautifully for sensitive skin."),
            ("NVR-AC-601", customers[0], 5, "Fits my laptop and gym essentials", "Very sturdy canvas that stands upright on its own. Love the tan leather handles."),
            ("NVR-BK-501", customers[1], 5, "Gorgeous print quality", "These look incredible on my living room shelf and the photography inside is inspiring."),
        ]
        for sku, user, rating, title, text in sample_reviews:
            Review.objects.get_or_create(
                user=user,
                product=products[sku],
                defaults={"rating": rating, "title": title, "review_text": text},
            )

        # 5. Seed Wishlist Item for Ananya
        WishlistItem.objects.get_or_create(user=customers[0], product=products["NVR-HK-302"])

        # 6. Seed Historical Sample Orders across past months (for Admin Charts & Tracking!)
        if not Order.objects.exists():
            now = timezone.now()
            order_plans = [
                (customers[0], 140, Order.OrderStatus.DELIVERED, Order.PaymentStatus.PAID, [("NVR-EL-101", 1)]),
                (customers[1], 110, Order.OrderStatus.DELIVERED, Order.PaymentStatus.PAID, [("NVR-FA-201", 1), ("NVR-AC-602", 1)]),
                (customers[2], 82, Order.OrderStatus.DELIVERED, Order.PaymentStatus.PAID, [("NVR-HK-301", 1), ("NVR-BT-401", 2)]),
                (customers[0], 52, Order.OrderStatus.DELIVERED, Order.PaymentStatus.PAID, [("NVR-BK-501", 1)]),
                (customers[1], 28, Order.OrderStatus.DELIVERED, Order.PaymentStatus.PAID, [("NVR-EL-102", 1), ("NVR-FA-202", 1)]),
                (customers[2], 9, Order.OrderStatus.SHIPPED, Order.PaymentStatus.PENDING, [("NVR-AC-601", 1)]),
                (customers[0], 3, Order.OrderStatus.PROCESSING, Order.PaymentStatus.PENDING, [("NVR-HK-302", 1), ("NVR-BT-402", 1)]),
                (customers[1], 1, Order.OrderStatus.ORDER_PLACED, Order.PaymentStatus.PENDING, [("NVR-FA-201", 1)]),
            ]
            for idx, (user, days_ago, status_code, pay_status, line_items) in enumerate(order_plans, start=1):
                created_dt = now - timedelta(days=days_ago)
                subtotal = Decimal("0.00")
                discount_total = Decimal("0.00")
                for sku, qty in line_items:
                    p = products[sku]
                    subtotal += p.effective_price * qty
                    discount_total += (p.price - p.effective_price) * qty
                delivery = Decimal("0.00") if subtotal >= settings.FREE_SHIPPING_THRESHOLD else settings.FLAT_SHIPPING_FEE
                order = Order.objects.create(
                    order_number=f"NVR-{created_dt.strftime('%Y%m%d')}-SEED0{idx}",
                    user=user,
                    full_name=user.full_name,
                    phone=user.phone,
                    email=user.email,
                    street_address=user.default_address,
                    city=user.default_city,
                    state=user.default_state,
                    postal_code=user.default_postal_code,
                    country="India",
                    subtotal=subtotal,
                    discount_amount=discount_total,
                    delivery_charge=delivery,
                    tax_amount=Decimal("0.00"),
                    total_amount=subtotal + delivery,
                    payment_method=Order.PaymentMethod.COD,
                    payment_status=pay_status,
                    order_status=status_code,
                    created_at=created_dt,
                )
                for sku, qty in line_items:
                    p = products[sku]
                    OrderItem.objects.create(
                        order=order,
                        product=p,
                        product_name=p.name,
                        product_image_url=p.image.url if p.image else "",
                        quantity=qty,
                        price_at_purchase=p.effective_price,
                        original_price_at_purchase=p.price,
                    )
                # Populate tracking timeline history up to current status
                try:
                    stop_idx = Order.STATUS_FLOW.index(status_code)
                except ValueError:
                    stop_idx = 0
                for step_i in range(stop_idx + 1):
                    step_code = Order.STATUS_FLOW[step_i]
                    OrderStatusHistory.objects.create(
                        order=order,
                        status=step_code,
                        note=f"Order status updated to {dict(Order.OrderStatus.choices)[step_code]}.",
                        updated_by=admin_user if step_i > 0 else user,
                        created_at=created_dt + timedelta(hours=step_i * 6),
                    )

        self.stdout.write(self.style.SUCCESS("Novara seed data created successfully!"))
        self.stdout.write("  Admin Login:    admin@novara.shop / Admin@12345")
        self.stdout.write("  Customer Login: ananya.rao@example.com / Customer@123")
