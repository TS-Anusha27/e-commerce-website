import json
from decimal import Decimal
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import NewsletterSubscriber, User, WishlistItem
from cart.models import Cart, CartItem
from categories.models import Category
from orders.models import Order
from products.models import Product
from reviews.models import Review


class EcommerceFullFlowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser(
            email="admin@test.com",
            full_name="Test Admin",
            password="StrongAdminPassword123!",
        )
        self.customer = User.objects.create_user(
            email="alice@test.com",
            full_name="Alice Customer",
            phone="+91 99999 00001",
            password="StrongUserPassword123!",
        )
        self.other_customer = User.objects.create_user(
            email="bob@test.com",
            full_name="Bob Customer",
            password="StrongUserPassword123!",
        )

        self.cat_elec = Category.objects.create(name="Electronics", icon="bi-headphones")
        self.cat_books = Category.objects.create(name="Books", icon="bi-book")

        self.p1 = Product.objects.create(
            name="Studio Wireless Headphones",
            sku="TST-001",
            category=self.cat_elec,
            description="Crisp sound and ANC.",
            price=Decimal("5000.00"),
            discounted_price=Decimal("4000.00"),
            stock_quantity=5,
            is_featured=True,
            is_bestseller=True,
        )
        self.p2 = Product.objects.create(
            name="Minimalist Design Book",
            sku="TST-002",
            category=self.cat_books,
            description="Hardcover monograph.",
            price=Decimal("1200.00"),
            stock_quantity=10,
        )
        self.p_oos = Product.objects.create(
            name="Sold Out Item",
            sku="TST-003",
            category=self.cat_books,
            description="Currently unavailable.",
            price=Decimal("800.00"),
            stock_quantity=0,
        )

    def test_public_storefront_pages_render(self):
        for url in [
            reverse("products:home"),
            reverse("products:shop"),
            reverse("products:categories"),
            reverse("products:detail", args=[self.p1.slug]),
            reverse("products:about"),
            reverse("products:contact"),
            reverse("products:privacy"),
            reverse("products:terms"),
            reverse("accounts:login"),
            reverse("accounts:register"),
            reverse("cart:detail"),
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed rendering {url}")

    def test_registration_duplicate_email_prevention(self):
        resp = self.client.post(
            reverse("accounts:register"),
            {
                "full_name": "Duplicate Alice",
                "email": "alice@test.com",
                "phone": "1234567890",
                "password": "NewStrongPassword99!",
                "confirm_password": "NewStrongPassword99!",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "already exists")

        # Valid registration succeeds
        resp2 = self.client.post(
            reverse("accounts:register"),
            {
                "full_name": "Charlie New",
                "email": "charlie@test.com",
                "phone": "9876543210",
                "password": "NewStrongPassword99!",
                "confirm_password": "NewStrongPassword99!",
            },
        )
        self.assertEqual(resp2.status_code, 302)
        self.assertTrue(User.objects.filter(email="charlie@test.com").exists())

    def test_shop_search_filter_and_sort(self):
        resp = self.client.get(reverse("products:shop"), {"q": "Headphones"})
        self.assertContains(resp, self.p1.name)
        self.assertNotContains(resp, self.p2.name)

        resp_cat = self.client.get(reverse("products:shop"), {"category": self.cat_books.slug})
        self.assertContains(resp_cat, self.p2.name)
        self.assertNotContains(resp_cat, self.p1.name)

        resp_offer = self.client.get(reverse("products:shop"), {"offers": "1"})
        self.assertContains(resp_offer, self.p1.name)
        self.assertNotContains(resp_offer, self.p2.name)

        api_resp = self.client.get("/api/products/", {"sort": "price_asc"})
        self.assertEqual(api_resp.status_code, 200)
        prices = [float(p["effective_price"]) for p in api_resp.data["results"]]
        self.assertEqual(prices, sorted(prices))

    def test_cart_stock_validation_and_persistence(self):
        self.client.force_login(self.customer)
        # Adding out-of-stock fails
        r_oos = self.client.post(
            "/api/cart/items/",
            data=json.dumps({"product_id": self.p_oos.id, "quantity": 1}),
            content_type="application/json",
        )
        self.assertEqual(r_oos.status_code, 400)

        # Adding more than stock fails
        r_over = self.client.post(
            "/api/cart/items/",
            data=json.dumps({"product_id": self.p1.id, "quantity": 99}),
            content_type="application/json",
        )
        self.assertEqual(r_over.status_code, 400)

        # Valid add succeeds and persists in DB
        r_ok = self.client.post(
            "/api/cart/items/",
            data=json.dumps({"product_id": self.p1.id, "quantity": 2}),
            content_type="application/json",
        )
        self.assertEqual(r_ok.status_code, 200)
        self.assertEqual(r_ok.data["cart"]["totals"]["item_count"], 2)
        self.assertEqual(r_ok.data["cart"]["totals"]["subtotal"], "8000.00")

        cart = Cart.objects.get(user=self.customer)
        self.assertEqual(cart.items.first().quantity, 2)

    def test_checkout_snapshot_price_tracking_and_cancel_restores_stock(self):
        self.client.force_login(self.customer)
        self.client.post(
            "/api/cart/items/",
            data=json.dumps({"product_id": self.p1.id, "quantity": 2}),
            content_type="application/json",
        )

        # Place order via checkout view
        resp = self.client.post(
            reverse("orders:checkout"),
            {
                "full_name": "Alice Customer",
                "phone": "+91 99999 00001",
                "email": "alice@test.com",
                "street_address": "12 MG Road",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560001",
                "country": "India",
                "payment_method": "cod",
            },
        )
        self.assertEqual(resp.status_code, 302)
        order = Order.objects.get(user=self.customer)
        self.assertEqual(order.total_amount, Decimal("8000.00"))
        self.assertEqual(order.items.first().price_at_purchase, Decimal("4000.00"))

        # Stock decremented
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.stock_quantity, 3)

        # Price change does NOT alter historical order snapshot
        self.p1.discounted_price = Decimal("4500.00")
        self.p1.save()
        order.refresh_from_db()
        self.assertEqual(order.items.first().price_at_purchase, Decimal("4000.00"))

        # Other user cannot view Alice's order (404)
        self.client.force_login(self.other_customer)
        r_other = self.client.get(reverse("orders:detail", args=[order.order_number]))
        self.assertEqual(r_other.status_code, 404)

        # Admin updates status, customer sees it in tracking API
        self.client.force_login(self.admin)
        r_admin_upd = self.client.patch(
            f"/api/admin/orders/{order.order_number}/status/",
            data=json.dumps({"order_status": "order_confirmed", "note": "Verified by warehouse"}),
            content_type="application/json",
        )
        self.assertEqual(r_admin_upd.status_code, 200)

        self.client.force_login(self.customer)
        r_track = self.client.get(f"/api/orders/{order.order_number}/track/")
        self.assertEqual(r_track.status_code, 200)
        self.assertEqual(r_track.data["order_status"], "order_confirmed")

        # Cancel order restores stock
        r_cancel = self.client.post(reverse("orders:cancel", args=[order.order_number]))
        self.assertEqual(r_cancel.status_code, 302)
        self.p1.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(order.order_status, Order.OrderStatus.CANCELLED)
        self.assertEqual(self.p1.stock_quantity, 5)

    def test_rbac_blocks_normal_user_from_admin(self):
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(reverse("dashboard:overview")).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/stats/").status_code, 403)
        self.assertEqual(self.client.get("/api/admin/users/").status_code, 403)
        self.assertEqual(
            self.client.post(
                "/api/products/",
                data=json.dumps({"name": "Hack Product"}),
                content_type="application/json",
            ).status_code,
            403,
        )

        # Admin CAN access all dashboard pages & stats API
        self.client.force_login(self.admin)
        for url_name in [
            "dashboard:overview",
            "dashboard:products",
            "dashboard:product_create",
            "dashboard:categories",
            "dashboard:orders",
            "dashboard:users",
            "dashboard:inventory",
        ]:
            self.assertEqual(self.client.get(reverse(url_name)).status_code, 200, f"Admin failed on {url_name}")
        r_stats = self.client.get("/api/admin/stats/")
        self.assertEqual(r_stats.status_code, 200)
        self.assertTrue(r_stats.data["success"])

    def test_reviews_wishlist_and_newsletter(self):
        # Newsletter
        rn = self.client.post(
            "/api/auth/newsletter/",
            data=json.dumps({"email": "news@test.com"}),
            content_type="application/json",
        )
        self.assertEqual(rn.status_code, 201)
        self.assertTrue(NewsletterSubscriber.objects.filter(email="news@test.com").exists())

        # Wishlist & Review
        self.client.force_login(self.customer)
        rw = self.client.post(f"/api/auth/wishlist/toggle/{self.p1.id}/")
        self.assertEqual(rw.status_code, 200)
        self.assertTrue(rw.data["in_wishlist"])
        self.assertEqual(WishlistItem.objects.filter(user=self.customer).count(), 1)

        rr = self.client.post(
            f"/api/reviews/product/{self.p1.id}/",
            data=json.dumps({"rating": 5, "title": "Great!", "review_text": "Loved it."}),
            content_type="application/json",
        )
        self.assertEqual(rr.status_code, 201)
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.rating, Decimal("5.00"))
        self.assertEqual(self.p1.review_count, 1)
        self.assertEqual(Review.objects.count(), 1)
