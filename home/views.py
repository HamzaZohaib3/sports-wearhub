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

def logout(request):
    request.session.flush()
    return redirect("home")

def cart(request):
    if not request.session.get("username"):
        return redirect("registration")
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")
    product = cart_model.objects.select_related('f_id').all()
    total_price = 0
    total_items = 0
    for item in product:
        total_price += item.f_id.price * item.quantity
        total_items += item.quantity
    context = {'cart_items':product,'total_price': total_price,'total_items': total_items,}
    return render(request,"cart.html",context)

def increase(request, id):
    item = get_object_or_404(cart_model, id=id)
    if item.quantity < item.f_id.quantity:
        item.quantity += 1
        item.save()
    return redirect("cart")


def decrease(request, id):
    item = get_object_or_404(cart_model, id=id)
    if item.quantity > 1:
        item.quantity -= 1
        item.save()
    else:
        item.delete()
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
    return render(request,"contact.html")

def about(request):
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")
    return render(request,"about.html")

def orders(request):
    if not request.session.get("email"):
        return redirect("registration")
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")
    user_email = request.session.get("email")
    orders_list = order.objects.filter(user_email=user_email).order_by('-id')
    return render(request, "order.html", {"orders": orders_list})

def checkout(request):
    if not request.session.get("username"):
        return redirect("registration")
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")
    
    user_email = request.session.get("email")
    cart_items = cart_model.objects.filter(user__email=user_email).select_related('f_id', 'f_id__owner')

    if not cart_items.exists():
        messages.error(request, "Your cart is empty!")
        return redirect("cart")

    owner_wise_items = {}

    for item in cart_items:
        owner = item.f_id.owner
        if owner not in owner_wise_items:
            owner_wise_items[owner] = []
        owner_wise_items[owner].append(item)

    for owner, items in owner_wise_items.items():
        total_price = sum(i.f_id.price * i.quantity for i in items)

        new_order = order.objects.create(user_email=user_email,owner=owner,total_price=total_price)

        for item in items:
            order_item.objects.create(order=new_order,product=item.f_id,owner=owner,quantity=item.quantity,price=item.f_id.price)

    cart_items.delete()

    messages.success(request, "Orders placed successfully!")
    return redirect("orders")


def products(request, category):
    if not request.session.get("username"):
        return redirect("registration")
    if request.session.get("checkbox") is True:
        messages.error(request, "Merchants are not allowed to access customer pages.")
        return redirect("owner")

    items = product.objects.filter(category__iexact=category)

    search_query = request.GET.get("search", "")
    if search_query:
        items = items.filter(name__icontains=search_query)

    context = {"products": items,"category": category,"search_query": search_query}
    return render(request, "product.html", context)

def add_cart(request, id):
    if not request.session.get("username"):
        return redirect("registration")

    user_email = request.session.get("email")
    user = Customuser.objects.get(email=user_email)
    prod = product.objects.get(id=id)
    cart_item, created = cart_model.objects.get_or_create(user=user, f_id=prod)

    if not created:
        if cart_item.quantity < prod.quantity:
            cart_item.quantity += 1
            cart_item.save()
            messages.success(request, "Quantity updated in your cart.")
        else:
            messages.error(request, f"Cannot add more than {prod.quantity} items of {prod.name}.")
    else:
        if prod.quantity > 0:
            cart_item.quantity = 1
            cart_item.save()
            messages.success(request, f"{prod.name} added to cart!")
        else:
            messages.warning(request, f"{prod.name} is out of stock.")

    return redirect("product", category=prod.category)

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
        quantity = request.POST.get("quantity")
        category = request.POST.get("category").lower()
        description = request.POST.get("description")
        picture = request.FILES.get("picture")

        product.objects.create(owner=owner,name=name,price=price,description=description,picture=picture,quantity=quantity,category=category)

        messages.success(request, "Product added to your Inventory")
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

    products = product.objects.filter(owner=owner)
    search_query = request.GET.get("search", "")
    if search_query:
        products = products.filter(name__icontains=search_query)

    return render(request, "inventory_management.html", {'products': products, 'search_query': search_query})


def edit(request, id):
    if not request.session.get("email"):
        return redirect("registration")

    prod = product.objects.get(id=id)
    
    if prod.owner.email != request.session.get("email"):
        return redirect("inventory_management")

    if request.method == "POST":
        prod.price = request.POST.get("price")
        prod.quantity = request.POST.get("quantity")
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

        if new_status in ["Delivered"] and order_obj.status not in ["Delivered"]:

            order_items = order_obj.items.select_related("product")

            for item in order_items:
                product = item.product
                if product.quantity < item.quantity:
                    messages.error(request,f"Not enough stock for {product.name}.")
                    return redirect("owner_order")

            for item in order_items:
                product = item.product
                product.quantity -= item.quantity
                product.save()

        order_obj.status = new_status
        order_obj.save()

        messages.success(request, f"Order #{id} updated to {new_status}")

    return redirect("owner_order")

def registration(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password1= request.POST.get("password1")
        password2= request.POST.get("password2")
        checkbox= True if request.POST.get("checkbox") else False
        password_validator = RegexValidator(regex=r'^(?=.*[A-Z])(?=.*[!@#$%^&*(),.?:|<>]).{8,}$')
        email_validator = RegexValidator(regex=r'^[\w\.-]+@[\w\.-]+\.\w+$')
        try:
            email_validator(email)
        except:
            messages.error(request,"Invalid email!!")
            return redirect("registration")
        try:
            password_validator(password1)
        except:
            messages.error(request,"Password must be at least 8 characters long, contain one capital letter and one special character.")
            return redirect("registration")
        if password1 != password2:
            messages.error(request,"Passwords do not match!")
            return redirect("registration")
        
        if Customuser.objects.filter(email = email).exists():
            messages.error(request,"Email already exist")
            return redirect("registration")
        
        hash_password = make_password(password1)
        Customuser.objects.create(username=username ,password=hash_password ,email=email ,checkbox=checkbox)
        messages.success(request,"Account created successfully!")
        return redirect("login")
    
    return render(request,"registration.html")

def login(request):
    if request.method == "POST":
        
        email = request.POST.get("email")
        password = request.POST.get("password")
        
        if Customuser.objects.filter(email = email).exists():
            user = Customuser.objects.get(email = email)
            request.session['username'] = user.username
            request.session['email'] = user.email
            request.session['checkbox'] = user.checkbox

            if check_password(password,user.password):

                if user.checkbox:
                    return redirect("owner")
                else:
                    return redirect("home")
            else:
                messages.error(request,"Wrong Password!")
                return render(request,"login.html")
        else:
            messages.error(request,"Invalid Email!")
            return render(request,"login.html")
            
    return render(request,"login.html")
   