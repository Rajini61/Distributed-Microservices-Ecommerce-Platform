import re
from datetime import timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.db.models import Case, IntegerField, Max, Min, Q, Value, When
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from orders.models import Order
from products.forms import ProductForm
from products.models import Product, Wishlist
from users.models import User
from users.views import role_required


def _session_user(request):
    """Return the user stored in the custom session-based login."""
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return User.objects.filter(id=user_id).first()


def products(request):
    return render(request, 'products.html')


def _build_filter_url(path, current_params, **updates):
    """Return a URL retaining current query params with requested updates."""
    params = current_params.copy()
    for key, val in updates.items():
        if val is None or val == "" or val == "all":
            params.pop(key, None)
        else:
            params[key] = str(val)
    query_str = urlencode(params)
    return f"{path}?{query_str}" if query_str else path


# Sidebar product-type links. Clothing types are matched against the stored
# product/category type so "Shirts" does not also pick up "T-Shirts".
_TYPE_ALIASES = {
    "shirts": ("shirt",),
    "t-shirts": ("t-shirt", "t shirt", "tshirt"),
    "jeans": ("jean",),
    "trousers": ("trouser",),
    "jackets": ("jacket",),
    "hoodies": ("hoodie",),
    "sweatshirts": ("sweatshirt",),
    "dresses": ("dress",),
    "tops": ("top",),
    "kurtis": ("kurti", "kurta", "kurtha"),
    "sarees": ("saree",),
    "leggings": ("legging",),
    "skirts": ("skirt",),
}

# Accessories all share a generic product_type, so their sub-types are matched
# against the product name as well (e.g. the "handbag" product).
_ACCESSORY_TYPE_TERMS = {
    "handbags": ("handbag", "hand bag"),
    "belts": ("belt",),
    "caps": ("cap",),
    "scarves": ("scarf", "scarve"),
}


def _product_type_filter(value):
    """Build a Q object for a sidebar product-type link such as Shirts/Handbags."""
    key = value.strip().lower()

    if key in _ACCESSORY_TYPE_TERMS:
        query = Q()
        for term in _ACCESSORY_TYPE_TERMS[key]:
            query |= Q(product_name__icontains=term)
            query |= Q(product_type__icontains=term)
            query |= Q(category_type__icontains=term)
        return query

    variants = {value.strip()}
    variants.update(_TYPE_ALIASES.get(key, ()))
    if len(key) > 3 and key.endswith("s"):
        variants.add(key[:-1])

    query = Q()
    for variant in variants:
        query |= Q(product_type__iexact=variant)
        query |= Q(category_type__iexact=variant)
    return query


# Search-box aliases. Customers type words such as "tshirts" while the catalogue
# stores "T-Shirts", "T-Shirt" or "tshirt", so compare against every spelling.
_SEARCH_ALIASES = {
    "tshirt": ("tshirt", "t-shirt", "t shirt", "tshirts", "t-shirts"),
    "handbag": ("handbag", "hand bag", "handbags"),
    "kurta": ("kurta", "kurti", "kurtha", "kurtas", "kurtis"),
    "kurti": ("kurta", "kurti", "kurtha", "kurtas", "kurtis"),
    "kurtha": ("kurta", "kurti", "kurtha", "kurtas", "kurtis"),
}


def _search_variants(term):
    """Return the stored spellings that should match a typed search word."""
    variants = []

    def add(value):
        value = value.strip()
        if value and value.lower() not in [item.lower() for item in variants]:
            variants.append(value)

    add(term)
    key = re.sub(r"[^a-z0-9]+", "", term.lower())
    if key:
        add(key)
        keys = [key]
        # Handle both "tshirt"/"tshirts" without requiring the customer to
        # know how the catalogue pluralises a type.
        if len(key) > 3 and key.endswith("s"):
            keys.append(key[:-1])
        elif len(key) > 3:
            keys.append(key + "s")
        for candidate in keys:
            add(candidate)
            for alias in _SEARCH_ALIASES.get(candidate, ()):
                add(alias)
    return variants


def _search_term_groups(query):
    """Group search words so spaced aliases such as "t shirts" stay together."""
    full_key = re.sub(r"[^a-z0-9]+", "", query.lower())
    keys = [full_key]
    if len(full_key) > 3 and full_key.endswith("s"):
        keys.append(full_key[:-1])
    elif len(full_key) > 3:
        keys.append(full_key + "s")
    for key in keys:
        if key in _SEARCH_ALIASES:
            return [list(_SEARCH_ALIASES[key])]
    return [_search_variants(term) for term in query.split()]


def product_listing(request):
    products_qs = Product.objects.filter(is_active=True).select_related("user")

    # Query parameters
    search_query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    gender = request.GET.get("gender", "").strip()
    product_type = request.GET.get("type", request.GET.get("product_type", "")).strip()
    brand = request.GET.get("brand", "").strip()
    size = request.GET.get("size", "").strip()
    color = request.GET.get("color", "").strip()
    fabric = request.GET.get("fabric", "").strip()
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    sort = request.GET.get("sort", "featured").strip()

    # Context variables for the filter form
    active_category = category or "all"
    current_gender = gender or None
    current_type = product_type or None
    current_brand = brand or None
    current_size = size or None
    current_sort = sort or "featured"

    # Price range context - use sensible defaults
    db_min_price = 0
    db_max_price = 1000
    current_max_price = max_price or db_max_price
    current_min_price = min_price or db_min_price

    # Normalize category slug (e.g. "Western Wear" -> "western-wear")
    cat_slug = category.lower().replace(" ", "-").replace(chr(39), "") if category else ""

    # Apply Category-level Filter
    category_label = "All Clothing"  # Default value
    if cat_slug in ("men", "mens"):
        products_qs = products_qs.filter(gender__iexact="Men")
        active_category = "men"
        category_label = "Men"
    elif cat_slug in ("women", "women"):
        products_qs = products_qs.filter(gender__iexact="Women")
        active_category = "women"
        category_label = "Women"
    elif cat_slug in ("kids", "kids"):
        products_qs = products_qs.filter(gender__iexact="Kids")
        active_category = "kids"
        category_label = "Kids"
    elif cat_slug in ("unisex",):
        products_qs = products_qs.filter(gender="Unisex")
        active_category = "unisex"
        category_label = "Unisex"
    elif cat_slug in ("ethnic-wear",):
        # Filter by category_type containing 'ethnic' (case-insensitive)
        products_qs = products_qs.filter(category_type__icontains="ethnic")
        active_category = "ethnic-wear"
        category_label = "Ethnic Wear"
    elif cat_slug in ("casual-wear",):
        # Filter by category_type containing 'casual' (handles typo 'cuasual')
        products_qs = products_qs.filter(category_type__icontains="casual")
        active_category = "casual-wear"
        category_label = "Casual Wear"
    elif cat_slug in ("formal-wear",):
        products_qs = products_qs.filter(category_type__icontains="formal")
        active_category = "formal-wear"
        category_label = "Formal Wear"
    elif cat_slug in ("traditional-wear",):
        products_qs = products_qs.filter(category_type__icontains="traditional")
        active_category = "traditional-wear"
        category_label = "Traditional Wear"
    elif cat_slug in ("western-wear",):
        products_qs = products_qs.filter(category_type__icontains="western")
        active_category = "western-wear"
        category_label = "Western Wear"
    elif cat_slug in ("accessories",):
        # "Accessories" does not contain the substring "accessory", so match the
        # shared stem plus the accessory product types offered in the vendor form.
        accessory_q = (
            Q(category_type__icontains="accessor")
            | Q(product_type__icontains="accessor")
        )
        for accessory_type in ("Handbags", "Belts", "Caps", "Scarves"):
            accessory_q |= Q(product_type__iexact=accessory_type)
            accessory_q |= Q(category_type__iexact=accessory_type)
        products_qs = products_qs.filter(accessory_q)
        active_category = "accessories"
        category_label = "Accessories"
    elif cat_slug == "new-arrivals":
        # Sort by most recently created
        products_qs = products_qs.order_by("-created_at")
        active_category = "new-arrivals"
        category_label = "New Arrivals"
    elif cat_slug == "sale":
        # No sale/discount field exists, show all products
        active_category = "sale"
        category_label = "Sale"

    # Apply search filter (case-insensitive, matches across the key product fields)
    if search_query:
        search_fields = (
            "product_name",
            "brand",
            "product_type",
            "category_type",
            "gender",
            "fabric",
            "color",
            "quality",
            "product_review",
        )
        # Every word must match at least one field, so "traditional wear"
        # narrows the results instead of matching either word alone. Each word
        # is expanded to its catalogue spellings first, so "tshirts" also
        # finds products stored as "T-Shirts", "T-Shirt" or "tshirt".
        for variants in _search_term_groups(search_query):
            term_q = Q()
            for field in search_fields:
                for variant in variants:
                    term_q |= Q(**{f"{field}__icontains": variant})
            products_qs = products_qs.filter(term_q)

    # Apply price filter if provided
    if min_price:
        try:
            min_p = float(min_price)
            products_qs = products_qs.filter(price__gte=min_p)
        except ValueError:
            pass
    if max_price:
        try:
            max_p = float(max_price)
            products_qs = products_qs.filter(price__lte=max_p)
        except ValueError:
            pass

    # Apply gender filter (from the separate gender parameter)
    if current_gender:
        products_qs = products_qs.filter(gender__iexact=current_gender)

    # Apply product-type filter (sidebar links such as type=Shirts or type=Handbags)
    if current_type:
        products_qs = products_qs.filter(_product_type_filter(current_type))

    # Apply sort
    if sort == "price_low":
        products_qs = products_qs.order_by("price")
    elif sort == "price_high":
        products_qs = products_qs.order_by("-price")
    elif sort == "newest":
        products_qs = products_qs.order_by("-id")

    return render(
        request,
        "product_listing.html",
        {
            "products": products_qs,
            "search_query": search_query,
            "active_category": active_category,
            "current_gender": current_gender,
            "current_type": current_type,
            "current_brand": current_brand,
            "current_size": current_size,
            "current_sort": current_sort,
            "db_min_price": db_min_price,
            "db_max_price": db_max_price,
            "current_max_price": current_max_price,
            "current_min_price": current_min_price,
            "category_label": category_label,
        },
    )


def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    is_in_wishlist = False
    user_id = request.session.get("user_id")
    if user_id:
        is_in_wishlist = Wishlist.objects.filter(user_id=user_id, product=product).exists()
    return render(request, "product_detail.html", {"product": product, "is_in_wishlist": is_in_wishlist})


@role_required("vendor")
def product_create(request):
    """Product creation form for vendors."""
    user = _session_user(request)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.user = user
            product.save()
            messages.success(request, "Product created successfully.")
            return redirect("product_listing")
    else:
        form = ProductForm()
    return render(request, "products_form.html", {"form": form})


@role_required("vendor")
def product_delete(request, product_id):
    """Delete a product (vendor only)."""
    user = _session_user(request)
    product = get_object_or_404(Product, id=product_id, user=user)
    product.delete()
    messages.success(request, "Product deleted successfully.")
    return redirect("product_listing")


@role_required("vendor")
def product_edit(request, product_id):
    """Edit a product (vendor only)."""
    user = _session_user(request)
    product = get_object_or_404(Product, id=product_id, user=user)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save(commit=False)
            product.user = user
            product.save()
            messages.success(request, "Product updated successfully.")
            return redirect("product_listing")
    else:
        form = ProductForm(instance=product)
    return render(
        request,
        "products_form.html",
        {"form": form, "mode": "edit", "product": product},
    )


def wishlist_add(request, product_id):
    """Add a product to the user's wishlist."""
    user = _session_user(request)
    product = get_object_or_404(Product, id=product_id, is_active=True)

    if not user or user.role != "customer":
        messages.info(request, "Please sign in to add products to your wishlist.")
        return redirect("products")

    # Check if product is already in wishlist
    existing = Wishlist.objects.filter(user=user, product=product).first()
    if existing:
        messages.info(request, "This product is already in your wishlist.")
        existing.delete()
    else:
        Wishlist.objects.create(user=user, product=product)
        messages.success(request, "Product added to your wishlist.")

    return redirect("product_detail", product_id=product.id)


def wishlist(request):
    """Display the user's wishlist."""
    user = _session_user(request)

    if not user or user.role != "customer":
        messages.info(request, "Please sign in to view your wishlist.")
        return redirect("products")

    wishlist_items = Wishlist.objects.filter(user=user).select_related("product")
    return render(request, "wishlist.html", {"wishlist_items": wishlist_items})


def wishlist_clear(request):
    """Clear the entire wishlist."""
    user = _session_user(request)

    if user and user.role == "customer":
        Wishlist.objects.filter(user=user).delete()
        messages.success(request, "Your wishlist has been cleared.")

    return redirect("wishlist")