# Bakery Management System

A full-stack web application for managing a bakery's products, inventory, and customer reviews with secure authentication.

## Features

- 🔐 **Secure User Authentication** - Registration and login with password hashing
- 👥 **Role-Based Access Control** - Admin and customer roles
- 📦 **Product Management** - Add, edit, and manage bakery products
- ⭐ **Product Reviews** - Customers can review and rate products (MongoDB)
- 💾 **Hybrid Database** - Oracle SQL for structured data + MongoDB for reviews
- 🛒 **Shopping Cart** - Add products to cart and checkout
- 📊 **Admin Dashboard** - View products and stock management

## Tech Stack

- **Backend**: Python Flask
- **Database**: 
  - Oracle SQL (Products, Users, Suppliers)
  - MongoDB (Product Reviews)
- **Frontend**: HTML, CSS, JavaScript
- **Security**: Werkzeug password hashing
- **ODM**: PyMongo

## Project Structure

```
Bakery_folder/
├── app.py                      # Main Flask application
├── create_admin.py            # Admin user creation script
├── requirements.txt           # Python dependencies
├── db/
│   ├── __init__.py
│   └── mongo_conn.py         # MongoDB connection
├── static/
│   ├── style.css             # Styling
│   ├── baker.avif
│   └── bakery.avif
└── templates/
    ├── home.html
    ├── login.html
    ├── signup.html
    ├── products.html
    ├── product_detail.html
    ├── add_product.html
    ├── edit_product.html
    ├── admin_products.html
    ├── cart.html
    ├── checkout_confirmation.html
    ├── stock_update.html
    └── report.html
```

## Installation

### Prerequisites
- Python 3.8+
- Oracle Database (configured)
- MongoDB (running on localhost:27017)

### Setup

1. Clone the repository
```bash
git clone https://github.com/yourusername/bakery-management-system.git
cd bakery-management-system
```

2. Create a virtual environment
```bash
python -m venv venv
source venv/Scripts/activate  # On Windows
```

3. Install dependencies
```bash
pip install -r requirements.txt
```

4. Configure Database Connections
Update the database credentials in `app.py`:
- Oracle connection details
- MongoDB connection string

5. Run the application
```bash
python app.py
```

6. Access the application
Open your browser and navigate to `http://localhost:5000`

## Database Setup

### Oracle Database
- Configure Oracle connection in `app.py`
- Ensure tables: `Suppliers`, `Products`, `Orders`, `Users`

### MongoDB
- Ensure MongoDB is running on `localhost:27017`
- Database: `BakeryNoSQL`
- Collections: `users`, `ProductReviews`

## Usage

- **Customer**: Sign up → Browse products → Add reviews → Checkout
- **Admin**: Login with admin credentials → Manage products → View stock reports

## Security

- Passwords are hashed using Werkzeug security
- Session management for user authentication
- Role-based access control prevents unauthorized access

## Future Enhancements

- Payment gateway integration
- Email notifications
- Advanced inventory analytics
- Multi-language support

## License

This project is open source and available under the MIT License.

## Author

Your Name - [Your LinkedIn Profile](https://linkedin.com)

