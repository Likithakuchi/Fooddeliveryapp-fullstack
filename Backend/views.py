import uuid
from bson import ObjectId
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_exempt
from .db import db


# ============================================================
# Helper: Serialize MongoDB/Fallback documents safely to JSON
# ============================================================

def clean_doc(doc):
    if doc is None:
        return None
    if isinstance(doc, list):
        return [clean_doc(d) for d in doc]
    new_doc = dict(doc)
    if '_id' in new_doc:
        new_doc['_id'] = str(new_doc['_id'])
    for k, v in new_doc.items():
        if isinstance(v, ObjectId):
            new_doc[k] = str(v)
        elif isinstance(v, list):
            new_doc[k] = [str(x) if isinstance(x, ObjectId) else x for x in v]
    return new_doc


def get_id_query(id_str):
    try:
        return {"_id": ObjectId(id_str)}
    except Exception:
        return {"_id": id_str}


# ============================================================
# Module 1 – Customer Management (4 APIs)
# ============================================================

@csrf_exempt
@api_view(['POST'])
def add_customer(request):
    """POST /customers/add/"""
    data = request.data
    required = ['full_name', 'email', 'phone', 'address', 'city']
    for field in required:
        if not data.get(field):
            return Response({"error": f"{field} is required"}, status=status.HTTP_400_BAD_REQUEST)

    # Check duplicate email
    existing = db.customers.find_one({"email": data['email']})
    if existing:
        return Response({"error": "Customer with this email already exists"}, status=status.HTTP_400_BAD_REQUEST)

    customer_doc = {
        "_id": str(data.get('customer_id') or uuid.uuid4()),
        "full_name": data['full_name'],
        "email": data['email'],
        "phone": data['phone'],
        "address": data['address'],
        "city": data['city'],
        "password": data.get('password', 'password123')
    }

    res = db.customers.insert_one(customer_doc)
    customer_doc['_id'] = res.inserted_id
    return Response({"message": "Customer added successfully", "customer": clean_doc(customer_doc)}, status=status.HTTP_201_CREATED)


@csrf_exempt
@api_view(['GET'])
def get_customers(request):
    """GET /customers/"""
    search = request.GET.get('search', '')
    if search:
        customers = db.customers.find({"full_name": {"$regex": search, "$options": "i"}})
    else:
        customers = db.customers.find({})
    return Response(clean_doc(customers))


@csrf_exempt
@api_view(['PUT'])
def update_customer(request, id):
    """PUT /customers/update/<id>/"""
    customer = db.customers.find_one(get_id_query(id))
    if not customer:
        return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)

    data = request.data
    updates = {}
    for field in ['full_name', 'email', 'phone', 'address', 'city', 'password']:
        if field in data:
            updates[field] = data[field]

    if updates:
        db.customers.update_one(get_id_query(id), {"$set": updates})

    updated = db.customers.find_one(get_id_query(id))
    return Response({"message": "Customer updated successfully", "customer": clean_doc(updated)})


@csrf_exempt
@api_view(['DELETE'])
def delete_customer(request, id):
    """DELETE /customers/delete/<id>/"""
    customer = db.customers.find_one(get_id_query(id))
    if not customer:
        return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)

    db.customers.delete_one(get_id_query(id))
    return Response({"message": "Customer deleted successfully"})


# ============================================================
# Customer Login API
# ============================================================

@csrf_exempt
@api_view(['POST'])
def customer_login(request):
    """POST /customers/login/"""
    data = request.data
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return Response({"error": "Email and password are required"}, status=status.HTTP_400_BAD_REQUEST)

    customer = db.customers.find_one({"email": email, "password": password})
    if not customer:
        return Response({"error": "Invalid email or password"}, status=status.HTTP_401_UNAUTHORIZED)

    return Response({
        "message": "Login successful",
        "customer": clean_doc(customer)
    })


# ============================================================
# Module 2 – Restaurant Management (4 APIs)
# ============================================================

@csrf_exempt
@api_view(['POST'])
def add_restaurant(request):
    """POST /restaurants/add/"""
    data = request.data
    required = ['restaurant_name', 'owner_name', 'location', 'cuisine']
    for field in required:
        if not data.get(field):
            return Response({"error": f"{field} is required"}, status=status.HTTP_400_BAD_REQUEST)

    restaurant_doc = {
        "_id": str(data.get('restaurant_id') or uuid.uuid4()),
        "restaurant_name": data['restaurant_name'],
        "owner_name": data['owner_name'],
        "location": data['location'],
        "cuisine": data['cuisine'],
        "rating": float(data.get('rating', 0)),
        "image_url": data.get('image_url', '')
    }

    res = db.restaurants.insert_one(restaurant_doc)
    restaurant_doc['_id'] = res.inserted_id
    return Response({"message": "Restaurant added successfully", "restaurant": clean_doc(restaurant_doc)}, status=status.HTTP_201_CREATED)


@csrf_exempt
@api_view(['GET'])
def get_restaurants(request):
    """GET /restaurants/"""
    search = request.GET.get('search', '')
    cuisine = request.GET.get('cuisine', '')
    location = request.GET.get('location', '')

    query = {}
    if search:
        query['restaurant_name'] = {"$regex": search, "$options": "i"}
    if cuisine:
        query['cuisine'] = {"$regex": cuisine, "$options": "i"}
    if location:
        query['location'] = {"$regex": location, "$options": "i"}

    restaurants = db.restaurants.find(query)
    return Response(clean_doc(restaurants))


@csrf_exempt
@api_view(['PUT'])
def update_restaurant(request, id):
    """PUT /restaurants/update/<id>/"""
    restaurant = db.restaurants.find_one(get_id_query(id))
    if not restaurant:
        return Response({"error": "Restaurant not found"}, status=status.HTTP_404_NOT_FOUND)

    data = request.data
    updates = {}
    for field in ['restaurant_name', 'owner_name', 'location', 'cuisine', 'image_url']:
        if field in data:
            updates[field] = data[field]
    if 'rating' in data:
        updates['rating'] = float(data['rating'])

    if updates:
        db.restaurants.update_one(get_id_query(id), {"$set": updates})

    updated = db.restaurants.find_one(get_id_query(id))
    return Response({"message": "Restaurant updated successfully", "restaurant": clean_doc(updated)})


@csrf_exempt
@api_view(['DELETE'])
def delete_restaurant(request, id):
    """DELETE /restaurants/delete/<id>/"""
    restaurant = db.restaurants.find_one(get_id_query(id))
    if not restaurant:
        return Response({"error": "Restaurant not found"}, status=status.HTTP_404_NOT_FOUND)

    db.restaurants.delete_one(get_id_query(id))
    return Response({"message": "Restaurant deleted successfully"})


# ============================================================
# Module 3 – Food Menu Management (4 APIs)
# ============================================================

@csrf_exempt
@api_view(['POST'])
def add_food(request):
    """POST /foods/add/"""
    data = request.data
    required = ['restaurant_name', 'food_name', 'category', 'price']
    for field in required:
        if not data.get(field):
            return Response({"error": f"{field} is required"}, status=status.HTTP_400_BAD_REQUEST)

    food_doc = {
        "_id": str(data.get('food_id') or uuid.uuid4()),
        "restaurant_name": data['restaurant_name'],
        "food_name": data['food_name'],
        "category": data['category'],
        "price": float(data['price']),
        "availability": data.get('availability', 'Available'),
        "image_url": data.get('image_url', '')
    }

    res = db.foods.insert_one(food_doc)
    food_doc['_id'] = res.inserted_id
    return Response({"message": "Food item added successfully", "food": clean_doc(food_doc)}, status=status.HTTP_201_CREATED)


@csrf_exempt
@api_view(['GET'])
def get_foods(request):
    """GET /foods/"""
    search = request.GET.get('search', '')
    restaurant = request.GET.get('restaurant', '')
    category = request.GET.get('category', '')

    query = {}
    if search:
        query['food_name'] = {"$regex": search, "$options": "i"}
    if restaurant:
        query['restaurant_name'] = {"$regex": restaurant, "$options": "i"}
    if category:
        query['category'] = {"$regex": category, "$options": "i"}

    foods = db.foods.find(query)
    return Response(clean_doc(foods))


@csrf_exempt
@api_view(['PUT'])
def update_food(request, id):
    """PUT /foods/update/<id>/"""
    food = db.foods.find_one(get_id_query(id))
    if not food:
        return Response({"error": "Food item not found"}, status=status.HTTP_404_NOT_FOUND)

    data = request.data
    updates = {}
    for field in ['restaurant_name', 'food_name', 'category', 'availability', 'image_url']:
        if field in data:
            updates[field] = data[field]
    if 'price' in data:
        updates['price'] = float(data['price'])

    if updates:
        db.foods.update_one(get_id_query(id), {"$set": updates})

    updated = db.foods.find_one(get_id_query(id))
    return Response({"message": "Food item updated successfully", "food": clean_doc(updated)})


@csrf_exempt
@api_view(['DELETE'])
def delete_food(request, id):
    """DELETE /foods/delete/<id>/"""
    food = db.foods.find_one(get_id_query(id))
    if not food:
        return Response({"error": "Food item not found"}, status=status.HTTP_404_NOT_FOUND)

    db.foods.delete_one(get_id_query(id))
    return Response({"message": "Food item deleted successfully"})


# ============================================================
# Module 4 – Cart Management (4 APIs)
# ============================================================

@csrf_exempt
@api_view(['POST'])
def add_cart(request):
    """POST /cart/add/"""
    data = request.data
    required = ['customer_name', 'food_name', 'quantity', 'price']
    for field in required:
        if not data.get(field):
            return Response({"error": f"{field} is required"}, status=status.HTTP_400_BAD_REQUEST)

    quantity = int(data['quantity'])
    price = float(data['price'])

    cart_doc = {
        "_id": str(data.get('cart_id') or uuid.uuid4()),
        "customer_name": data['customer_name'],
        "food_name": data['food_name'],
        "quantity": quantity,
        "price": price,
        "total_price": quantity * price,
        "image_url": data.get('image_url', ''),
        "restaurant_name": data.get('restaurant_name', '')
    }

    res = db.cart.insert_one(cart_doc)
    cart_doc['_id'] = res.inserted_id
    return Response({"message": "Item added to cart", "cart": clean_doc(cart_doc)}, status=status.HTTP_201_CREATED)


@csrf_exempt
@api_view(['GET'])
def get_cart(request):
    """GET /cart/"""
    customer = request.GET.get('customer', '')
    query = {}
    if customer:
        query['customer_name'] = {"$regex": customer, "$options": "i"}

    cart_items = db.cart.find(query)
    return Response(clean_doc(cart_items))


@csrf_exempt
@api_view(['PUT'])
def update_cart(request, id):
    """PUT /cart/update/<id>/"""
    cart_item = db.cart.find_one(get_id_query(id))
    if not cart_item:
        return Response({"error": "Cart item not found"}, status=status.HTTP_404_NOT_FOUND)

    data = request.data
    updates = {}
    if 'quantity' in data:
        quantity = int(data['quantity'])
        price = float(data.get('price', cart_item.get('price', 0)))
        updates['quantity'] = quantity
        updates['price'] = price
        updates['total_price'] = quantity * price
    if 'food_name' in data:
        updates['food_name'] = data['food_name']
    if 'customer_name' in data:
        updates['customer_name'] = data['customer_name']

    if updates:
        db.cart.update_one(get_id_query(id), {"$set": updates})

    updated = db.cart.find_one(get_id_query(id))
    return Response({"message": "Cart updated", "cart": clean_doc(updated)})


@csrf_exempt
@api_view(['DELETE'])
def delete_cart(request, id):
    """DELETE /cart/delete/<id>/"""
    cart_item = db.cart.find_one(get_id_query(id))
    if not cart_item:
        return Response({"error": "Cart item not found"}, status=status.HTTP_404_NOT_FOUND)

    db.cart.delete_one(get_id_query(id))
    return Response({"message": "Item removed from cart"})


# ============================================================
# Module 5 – Order Management (4 APIs)
# ============================================================

@csrf_exempt
@api_view(['POST'])
def add_order(request):
    """POST /orders/add/"""
    data = request.data
    required = ['customer_name', 'restaurant_name', 'order_items', 'total_amount']
    for field in required:
        if not data.get(field):
            return Response({"error": f"{field} is required"}, status=status.HTTP_400_BAD_REQUEST)

    order_doc = {
        "_id": str(data.get('order_id') or uuid.uuid4()),
        "customer_name": data['customer_name'],
        "restaurant_name": data['restaurant_name'],
        "order_items": data['order_items'],
        "total_amount": float(data['total_amount']),
        "payment_status": data.get('payment_status', 'Pending'),
        "delivery_status": data.get('delivery_status', 'Preparing')
    }

    res = db.orders.insert_one(order_doc)
    order_doc['_id'] = res.inserted_id
    return Response({"message": "Order placed successfully", "order": clean_doc(order_doc)}, status=status.HTTP_201_CREATED)


@csrf_exempt
@api_view(['GET'])
def get_orders(request):
    """GET /orders/"""
    customer = request.GET.get('customer', '')
    delivery_status = request.GET.get('status', '')

    query = {}
    if customer:
        query['customer_name'] = {"$regex": customer, "$options": "i"}
    if delivery_status:
        query['delivery_status'] = {"$regex": delivery_status, "$options": "i"}

    orders = db.orders.find(query)
    return Response(clean_doc(orders))


@csrf_exempt
@api_view(['PUT'])
def update_order(request, id):
    """PUT /orders/update/<id>/"""
    order = db.orders.find_one(get_id_query(id))
    if not order:
        return Response({"error": "Order not found"}, status=status.HTTP_404_NOT_FOUND)

    data = request.data
    updates = {}
    for field in ['customer_name', 'restaurant_name', 'order_items', 'payment_status', 'delivery_status']:
        if field in data:
            updates[field] = data[field]
    if 'total_amount' in data:
        updates['total_amount'] = float(data['total_amount'])

    if updates:
        db.orders.update_one(get_id_query(id), {"$set": updates})

    updated = db.orders.find_one(get_id_query(id))
    return Response({"message": "Order updated successfully", "order": clean_doc(updated)})


@csrf_exempt
@api_view(['DELETE'])
def delete_order(request, id):
    """DELETE /orders/delete/<id>/"""
    order = db.orders.find_one(get_id_query(id))
    if not order:
        return Response({"error": "Order not found"}, status=status.HTTP_404_NOT_FOUND)

    db.orders.delete_one(get_id_query(id))
    return Response({"message": "Order deleted successfully"})
