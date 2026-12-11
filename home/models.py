from django.db import models

# Create your models here.
class Customuser(models.Model):
    username = models.CharField(max_length=18)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)
    checkbox = models.BooleanField(default = False)
    
    def __str__(self):
        return self.email
    
class product(models.Model):
    owner = models.ForeignKey(Customuser, on_delete=models.CASCADE)
    name = models.CharField(max_length=30)
    price = models.IntegerField(default=1)
    description = models.TextField(default="")
    picture = models.ImageField('home', blank=True, null=True)
    category = models.CharField(max_length=30,default="cricket")
    quantity = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name

class cart_model(models.Model):
    
    user = models.ForeignKey(Customuser, on_delete=models.CASCADE)
    f_id = models.ForeignKey(product, on_delete=models.CASCADE)

    variation_type = models.CharField(max_length=50, null=True, blank=True)
    variation_value = models.CharField(max_length=50, null=True, blank=True)

    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.user.username} - {self.f_id.name}"

class order(models.Model):
    user_email = models.EmailField()
    owner = models.ForeignKey(Customuser, on_delete=models.CASCADE)
    total_price = models.IntegerField()
    status = models.CharField(max_length=20, default="Pending")
    date = models.DateTimeField(auto_now_add=True)
    delivery_address = models.TextField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)

    def __str__(self):
        return f"Order #{self.id}"
    
class order_item(models.Model):
    order = models.ForeignKey(order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(product, on_delete=models.SET_NULL, null=True, blank=True)
    owner = models.ForeignKey(Customuser, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    product_name = models.CharField(max_length=30, default="")
    product_picture = models.ImageField('home', blank=True, null=True) 
    price = models.IntegerField(default=0)
    variation_type = models.CharField(max_length=50, null=True, blank=True)
    variation_value = models.CharField(max_length=50, null=True, blank=True)

    def __str__(self):
        return f"{self.product_name} x {self.quantity} (Owner: {self.owner.username})"

class contact_us(models.Model):
    
    name = models.CharField(max_length=50)
    email = models.EmailField(max_length=254)
    subject = models.CharField(max_length=50)
    message = models.TextField(default = "")

    def __str__(self):
        return self.name
    
class ProductVariation(models.Model):
    product = models.ForeignKey(product, on_delete=models.CASCADE, related_name="variations")
    variation_type = models.CharField(max_length=50)   # Size / Color
    variation_value = models.CharField(max_length=50)  # Small / Red
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="variations/", blank=True, null=True)

    def __str__(self):
        return f"{self.product.name} - {self.variation_type}: {self.variation_value}"
    
    

class UserAddress(models.Model):
    user = models.ForeignKey(Customuser, on_delete=models.CASCADE)
    address = models.TextField()
    city = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    is_default = models.BooleanField(default=False)