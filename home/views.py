from django.shortcuts import render,redirect,get_object_or_404
from django.contrib import messages
from .models import *
from django.contrib.auth.hashers import make_password,check_password
from django.core.validators import RegexValidator

# Create your views here.
def home(request):
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")
    return render(request,"home.html")

def contact(request):
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        subject = request.POST.get("subject")
        message = request.POST.get("message")
        contact_us.objects.create(name=name,email=email,subject=subject,message=message)
        messages.success(request, "Your message has been sent successfully.")
    return render(request,"contact.html")

def about(request):
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")
    return render(request,"about.html")

def logout(request):
    request.session.flush()
    return redirect("home")

def cart(request):
    if not request.session.get("username"):
        return redirect(f"/login/?next=/cart/")
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")
    
    cart_items = cart_model.objects.filter(
        user__email=request.session.get("email")
    ).select_related('f_id').prefetch_related('f_id__variations')
    
    total_price = 0
    total_items = 0
    for item in cart_items:
        total_price += item.f_id.price * item.quantity
        total_items += item.quantity

    for item in cart_items:
        if item.variation_type and item.variation_value:
            variation = item.f_id.variations.filter(
                variation_type=item.variation_type,
                variation_value=item.variation_value
            ).first()
            item.stock_limit = variation.stock if variation else 0
        else:
            item.stock_limit = item.f_id.quantity

    context = {
        'cart_items': cart_items,
        'total_price': total_price,
        'total_items': total_items,
    }
    return render(request, "cart.html", context)

def increase(request, id):
    if request.method == "POST":
        item = get_object_or_404(cart_model, id=id)

        if item.variation_type and item.variation_value:
            variation = ProductVariation.objects.filter(
                product=item.f_id,
                variation_type=item.variation_type,
                variation_value=item.variation_value
            ).first()
            stock = variation.stock if variation else 0
        else:
            stock = item.f_id.quantity

        if item.quantity < stock:
            item.quantity += 1
            item.save()
        else:
            messages.warning(request, f"Maximum available stock reached for {item.f_id.name}.")

    return redirect("cart")


def decrease(request, id):
    if request.method == "POST":
        item = get_object_or_404(cart_model, id=id)
        if item.quantity > 1:
            item.quantity -= 1
            item.save()
        else:
            item.delete()
            messages.info(request, "Item removed from cart.")

    return redirect("cart")

def remove_from_cart(request, id):
    if not request.session.get("username"):
        return redirect("login")
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")
    cart_model.objects.filter(id=id).delete()
    messages.success(request, "Item removed from cart.")
    return redirect("cart")
    


def orders(request):
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")
    user_email = request.session.get("email")
    orders_list = order.objects.filter(user_email=user_email).order_by('-id')
    return render(request, "order.html", {"orders": orders_list})

def checkout(request):
    if not request.session.get("username"):
        return redirect(f"/login/?next=/checkout/")
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")

    user_email = request.session.get("email")
    cart_items = cart_model.objects.filter(user__email=user_email).select_related('f_id', 'f_id__owner')

    if not cart_items.exists():
        messages.error(request, "Your cart is empty!")
        return redirect("cart")

    if request.method == "POST":
        address = request.POST.get("address", "").strip()
        city = request.POST.get("city", "").strip()
        phone = request.POST.get("phone", "").strip()

        if not address or not city or not phone:
            messages.error(request, "Please fill in all delivery details.")
            return redirect("checkout")

        # ── stock check ──────────────────────────────────────────
        for item in cart_items:
            if item.variation_type and item.variation_value:
                variation = ProductVariation.objects.filter(
                    product=item.f_id,
                    variation_type=item.variation_type,
                    variation_value=item.variation_value
                ).first()
                available = variation.stock if variation else 0
            else:
                available = item.f_id.quantity

            if item.quantity > available:
                messages.error(request, f"Not enough stock for {item.f_id.name}" +
                    (f" ({item.variation_type}: {item.variation_value})" if item.variation_type else "") +
                    f". Only {available} left.")
                return redirect("cart")

        # ── create orders ─────────────────────────────────────────
        owner_wise_items = {}
        for item in cart_items:
            owner = item.f_id.owner
            if owner not in owner_wise_items:
                owner_wise_items[owner] = []
            owner_wise_items[owner].append(item)

        for owner, items in owner_wise_items.items():
            total_price = sum(i.f_id.price * i.quantity for i in items)
            new_order = order.objects.create(
                user_email=user_email,
                owner=owner,
                total_price=total_price,
                delivery_address=f"{address}, {city}",  # save address on order
                phone=phone,
            )

            for item in items:
                order_item.objects.create(
                    order=new_order,
                    product=item.f_id,
                    owner=owner,
                    quantity=item.quantity,
                    price=item.f_id.price,
                    product_name=item.f_id.name,
                    product_picture=item.f_id.picture.name if item.f_id.picture else "",
                    variation_type=item.variation_type,
                    variation_value=item.variation_value
                )

        cart_items.delete()
        messages.success(request, "Order placed successfully!")
        return redirect("orders")

    # GET — show checkout page with address form
    return render(request, "checkout.html", {"cart_items": cart_items})

def add_cart(request, id):
    if not request.session.get("username"):
        return redirect(f"/login/?next=/add_cart/{id}/")

    user = Customuser.objects.get(email=request.session.get("email"))
    prod = product.objects.get(id=id)

    variation_type = request.POST.get("variation_type") or None
    variation_value = request.POST.get("variation_value") or None

    variation = None
    if variation_type and variation_value:
        variation = ProductVariation.objects.filter(
            product=prod,
            variation_type=variation_type,
            variation_value=variation_value
        ).first()

    cart_item, created = cart_model.objects.get_or_create(
        user=user,
        f_id=prod,
        variation_type=variation_type,
        variation_value=variation_value
    )

    stock = variation.stock if variation else prod.quantity

    if not created:
        if cart_item.quantity < stock:
            cart_item.quantity += 1
            cart_item.save()
            messages.success(request, "Quantity updated in cart.")
        else:
            messages.error(request, "Stock limit reached.")
    else:
        if stock > 0:
            cart_item.quantity = 1
            cart_item.save()
            messages.success(request, f"{prod.name} added to cart!")
        else:
            cart_item.delete()
            messages.warning(request, f"{prod.name} is out of stock.")

    return redirect("product", category=prod.category)

def products(request, category):
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")

    items = product.objects.filter(category__iexact=category).prefetch_related("variations")

    search_query = request.GET.get("search", "")
    if search_query:
        items = items.filter(name__icontains=search_query)

    return render(request, "product.html", {
        "products": items,
        "category": category,
        "search_query": search_query
    })

def owner(request):
    if not request.session.get("username"):
        return redirect("registration")
    if request.session.get("checkbox") is False:
        messages.error(request, "Customers are not allowed to access merchant dashboard.")
        return redirect("home")
    owner_email = request.session.get("email")
    owner = Customuser.objects.filter(email=owner_email).first()
    if not owner:
        messages.error(request, "Owner not found!")
        return redirect("login")

    order_items = order_item.objects.filter(owner=owner).select_related('order', 'product').order_by('-order__date')

    for item in order_items:
        item.total_price = item.price * item.quantity
        
    total_sales = sum(item.total_price for item in order_items)

    return render(request, "owner.html", {"order_items": order_items,"total_sales": total_sales})

def addproduct(request):
    if not request.session.get("email"):
        return redirect("registration")

    if request.session.get("checkbox") is False:
        messages.error(request, "Customers are not allowed to access merchant dashboard.")
        return redirect("home")

    owner_email = request.session.get("email")
    owner = Customuser.objects.filter(email=owner_email).first()

    if not owner:
        return redirect("registration")

    if request.method == 'POST':

        name = request.POST.get("name")
        price = request.POST.get("price")
        category = request.POST.get("category").lower()
        description = request.POST.get("description")
        picture = request.FILES.get("picture")

        has_variations = request.POST.get("has_variations") == "1"
        quantity = request.POST.get("quantity") or 0
        
 
        new_product = product.objects.create(owner=owner,name=name,price=price,description=description,picture=picture,category=category,quantity=quantity if not has_variations else 0)
        

        if has_variations:

            i = 0
            while True:
                variation_name = request.POST.get(f"variation_name_{i}")

                if not variation_name:
                    break

                variation_values = request.POST.getlist(f"variation_value_{i}[]")
                variation_qtys = request.POST.getlist(f"variation_qty_{i}[]")
                variation_images = request.FILES.getlist(f"variation_image_{i}[]")

                for index, value in enumerate(variation_values):

                    qty = int(variation_qtys[index]) if index < len(variation_qtys) else 0

                    image = None
                    if variation_name.lower() in ["color", "colour"]:
                        if index < len(variation_images):
                            image = variation_images[index]

                    ProductVariation.objects.create(product=new_product,variation_type=variation_name,variation_value=value,stock=qty,image=image)

                i += 1


        else:
            new_product.quantity = quantity
            new_product.save()

        messages.success(request, "Product added successfully!")
        return redirect("inventory_management")

    return render(request, "addproduct.html")


def inventory_management(request):
    if not request.session.get("email"):
        return redirect("registration")

    if request.session.get("checkbox") is False:
        messages.error(request, "Customers are not allowed to access merchant dashboard.")
        return redirect("home")

    owner_email = request.session.get("email")
    owner = Customuser.objects.filter(email=owner_email).first()

    if not owner:
        return redirect("registration")

    search_query = request.GET.get("search", "")

    products = product.objects.filter(owner=owner).prefetch_related("variations")

    if search_query:
        products = products.filter(name__icontains=search_query)

    for p in products:

        variations = p.variations.all()

        if variations.exists():
            total_stock = sum(v.stock for v in variations)
        else:
            total_stock = p.quantity

        p.total_stock = total_stock

        if total_stock == 0:
            p.stock_status = "Out of Stock"
        elif total_stock <= 5:
            p.stock_status = "Low Stock"
        else:
            p.stock_status = "In Stock"

    return render(request, "inventory_management.html", {"products": products,"search_query": search_query})

def edit(request, id):
    if not request.session.get("email"):
        return redirect("registration")

    prod = product.objects.filter(id=id).first()

    if not prod:
        return redirect("inventory_management")

    if prod.owner.email != request.session.get("email"):
        return redirect("inventory_management")

    if request.method == "POST":

        prod.price = request.POST.get("price")
        prod.save()

        variations = ProductVariation.objects.filter(product=prod)

        if variations.exists():

            total_stock = 0

            for v in variations:
                new_stock = request.POST.get(f"variation_stock_{v.id}")

                if new_stock is not None and new_stock != "":
                    v.stock = int(new_stock)
                    v.save()

                total_stock += v.stock

            prod.quantity = total_stock
            prod.save()

        else:
            new_qty = request.POST.get("quantity")

            if new_qty is not None and new_qty != "":
                prod.quantity = int(new_qty)
                prod.save()

    return redirect("inventory_management")

def delete(request, id):
    if not request.session.get("email"):
        return redirect("registration")

    prod = product.objects.get(id=id)
    if prod.owner.email != request.session.get("email"):
        return redirect("inventory_management")

    prod.delete()
    messages.success(request, f"{prod.name} deleted successfully!")
    return redirect("inventory_management")

def owner_order(request):
    if not request.session.get("email"):
        return redirect("registration")
    if request.session.get("checkbox") is False:
        messages.error(request, "Customers are not allowed to access merchant dashboard.")
        return redirect("home")
    owner_email = request.session.get("email")
    owner = Customuser.objects.filter(email=owner_email).first()
    if not owner:
        messages.error(request, "Owner not found!")
        return redirect("login")

    order_items = order_item.objects.filter(owner=owner).select_related('order', 'product').order_by('-order__date')

    orders_dict = {}
    for item in order_items:
        order_id = item.order.id
        if order_id not in orders_dict:
            orders_dict[order_id] = {
                'order': item.order,
                'items': []
            }
        orders_dict[order_id]['items'].append(item)

    return render(request, "owner_order.html", {"orders_dict": orders_dict})

def owner_update_order(request, id):
    if not request.session.get("username"):
        return redirect("registration")
    if request.session.get("checkbox") is False:
        messages.error(request, "Customers are not allowed to access merchant dashboard.")
        return redirect("home")
    if request.method == "POST":
        order_obj = get_object_or_404(order, id=id)
        new_status = request.POST.get("status")

        if order_obj.status in ["Delivered", "Cancelled"]:
            messages.error(request, "This order status can no longer be changed.")
            return redirect("owner_order")

        if new_status == "Delivered" and order_obj.status != "Delivered":
            order_items = order_obj.items.select_related("product")

            for item in order_items:
                if not item.product:
                    continue

                if item.variation_type and item.variation_value:
                    variation = ProductVariation.objects.filter(
                        product=item.product,
                        variation_type=item.variation_type,
                        variation_value=item.variation_value
                    ).first()
                    if not variation or variation.stock < item.quantity:
                        messages.error(request, f"Not enough stock for {item.product_name} ({item.variation_type}: {item.variation_value}).")
                        return redirect("owner_order")
                else:
                    if item.product.quantity < item.quantity:
                        messages.error(request, f"Not enough stock for {item.product_name}.")
                        return redirect("owner_order")

            for item in order_items:
                if not item.product:
                    continue

                if item.variation_type and item.variation_value:
                    variation = ProductVariation.objects.filter(
                        product=item.product,
                        variation_type=item.variation_type,
                        variation_value=item.variation_value
                    ).first()
                    if variation:
                        variation.stock -= item.quantity
                        variation.save()
                else:
                    item.product.quantity -= item.quantity
                    item.product.save()

        order_obj.status = new_status
        order_obj.save()
        messages.success(request, f"Order #{id} updated to {new_status}")

    return redirect("owner_order")

        # try:
        #     password_validator(password1)
        # except:
        #     messages.error(request,"Password must be at least 8 characters long, contain one capital letter and one special character.")
        #     return redirect("registration")

def choose_role(request):
    return render(request, "choose_role.html")

def registration(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")
        checkbox = True if request.POST.get("checkbox") == "merchant" else False

        role = "merchant" if checkbox else "buyer"

        email_validator = RegexValidator(regex=r'^[\w\.-]+@[\w\.-]+\.\w+$')
        password_validator = RegexValidator(regex=r'^(?=.*[A-Z])(?=.*[!@#$%^&*(),.?:|<>]).{8,}$')

        try:
            email_validator(email)
        except:
            messages.error(request, "Invalid email!!")
            return redirect(f"/registration/?role={role}")

        try:
            password_validator(password1)
        except:
            messages.error(request, "Password must be at least 8 characters long, contain one capital letter and one special character.")
            return redirect(f"/registration/?role={role}")

        if password1 != password2:
            messages.error(request, "Passwords do not match!")
            return redirect(f"/registration/?role={role}")

        if Customuser.objects.filter(email=email).exists():
            messages.error(request, "Email already exists.")
            return redirect(f"/registration/?role={role}")

        hash_password = make_password(password1)
        Customuser.objects.create(username=username, password=hash_password, email=email, checkbox=checkbox)
        messages.success(request, "Account created successfully!")
        return redirect("login")

    role = request.GET.get("role", "")

    if not role:
        return redirect("choose_role")

    return render(request, "registration.html", {"role": role})

def login(request):
    if request.method == "POST":
        
        email = request.POST.get("email")
        password = request.POST.get("password")
        next_url = request.POST.get("next") or "home"
        
        if Customuser.objects.filter(email = email).exists():
            user = Customuser.objects.get(email = email)
            request.session['username'] = user.username
            request.session['email'] = user.email
            request.session['checkbox'] = user.checkbox

            if check_password(password,user.password):

                if user.checkbox:
                    return redirect("owner")
                else:
                    return redirect(next_url)
            else:
                messages.error(request,"Wrong Password!")
                return render(request,"login.html")
        else:
            messages.error(request,"Invalid Email!")
            return render(request,"login.html")
            
    next_url = request.GET.get("next", "")
    return render(request, "login.html", {"next": next_url})
   