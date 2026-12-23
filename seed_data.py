import os
from werkzeug.security import generate_password_hash
from database import get_direct_db_connection, init_db
from config import Config

def seed_database(db_path=None):
    """Seed initial admin and menu items for PAWA MACHIPS."""
    if db_path is None:
        db_path = Config.DATABASE_PATH

    # Initialize tables first if they don't exist
    init_db(db_path)

    conn = get_direct_db_connection(db_path)
    cursor = conn.cursor()

    # 1. Seed Admin User
    admin_username = "admin"
    admin_password = "admin123"
    cursor.execute("SELECT id FROM admins WHERE username = ?", (admin_username,))
    existing_admin = cursor.fetchone()

    if not existing_admin:
        hashed_pw = generate_password_hash(admin_password)
        cursor.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            (admin_username, hashed_pw)
        )
        print(f"Default admin created: '{admin_username}' with password: '{admin_password}'")
    else:
        print(f"Admin '{admin_username}' already exists.")

    # 2. Sample Tanzanian Menu Items
    foods_data = [
        # Chips
        {
            "name": "Chips Kavu (Plain Golden Fries)",
            "category": "Chips",
            "price": 3000.0,
            "description": "Freshly cut local potatoes, double-fried to crisp golden perfection. Served with signature pili-pili sauce and kachumbari.",
            "image": "chips_kavu.jpg",
            "available": 1
        },
        {
            "name": "Chips Kuku Robo (Chips & 1/4 Chicken)",
            "category": "Chips",
            "price": 8500.0,
            "description": "Generous serving of crispy chips served alongside a quarter piece of tender, spiced fried chicken and fresh kachumbari.",
            "image": "chips_kuku_robo.jpg",
            "available": 1
        },
        {
            "name": "Chips Kuku Nusu (Chips & 1/2 Chicken)",
            "category": "Chips",
            "price": 14000.0,
            "description": "Hearty platter of golden chips with half a succulent spiced chicken, chili dip, and fresh lime tomato salad.",
            "image": "chips_kavu_nusu.jpg",
            "available": 1
        },
        # Chips Mayai (Zege)
        {
            "name": "Chips Mayai (Classic Zege)",
            "category": "Chips Mayai",
            "price": 4500.0,
            "description": "The quintessential Tanzanian street food classic: hot chips bound in a fluffy 2-egg omelette with diced onions and coriander.",
            "image": "chips_mayai.jpg",
            "available": 1
        },
        {
            "name": "Chips Mayai Mishkaki",
            "category": "Chips Mayai",
            "price": 7500.0,
            "description": "Signature Zege loaded with 2 charcoal-grilled tender beef skewers, seasoned kachumbari, and homemade tamarind pili-pili.",
            "image": "chips_mayai_mishkaki.jpg",
            "available": 1
        },
        {
            "name": "Chips Mayai Special Cheese",
            "category": "Chips Mayai",
            "price": 6500.0,
            "description": "Fresh Zege packed with melted cheddar & mozzarella cheese, bell peppers, fresh herbs, and cracked black pepper.",
            "image": "chips_mayai_cheese.jpg",
            "available": 1
        },
        # Chicken
        {
            "name": "Kuku Choma Robo (1/4 Grilled Chicken)",
            "category": "Chicken",
            "price": 7000.0,
            "description": "Quarter local chicken marinated in ginger, garlic, crushed black pepper, and lime, char-grilled over open coals.",
            "image": "kuku_robo.jpg",
            "available": 1
        },
        {
            "name": "Kuku Choma Nusu (1/2 Grilled Chicken)",
            "category": "Chicken",
            "price": 13000.0,
            "description": "Half grilled Swahili-style chicken with smoky crust, tender juicy meat, served with pili-pili mbuzi sauce.",
            "image": "kuku_nusu.jpg",
            "available": 1
        },
        {
            "name": "Kuku Kavu Mzima (Full Fried Chicken)",
            "category": "Chicken",
            "price": 24000.0,
            "description": "Whole farm-fresh chicken marinated in coastal spices and deep fried till golden crispy. Perfect for groups and families.",
            "image": "kuku_mzima.jpg",
            "available": 1
        },
        # Beef
        {
            "name": "Mishkaki ya Ng'ombe (3 Skewers)",
            "category": "Beef",
            "price": 5000.0,
            "description": "Three skewers of tender prime beef cubes steeped in garlic, ginger, crushed green chillies, and grilled over charcoal embers.",
            "image": "mishkaki_ya_ngombe.jpg",
            "available": 1
        },
        {
            "name": "Sekela Beef Ribs Special",
            "category": "Beef",
            "price": 9000.0,
            "description": "Slow-grilled tender beef short ribs basted with aromatic Swahili BBQ marinade, served sizzling hot.",
            "image": "mbavu.jpg",
            "available": 1
        },
        # Fish
        {
            "name": "Samaki wa Kukaanga (Fried Tilapia)",
            "category": "Fish",
            "price": 12000.0,
            "description": "Fresh whole Lake Victoria Tilapia seasoned with coastal sea salt, garlic, lime, fried golden crisp with kachumbari.",
            "image": "samaki.jpg",
            "available": 1
        },
        {
            "name": "Samaki wa Nazi (Coconut Fish Fillet)",
            "category": "Fish",
            "price": 14000.0,
            "description": "Tender fish fillet simmered gently in rich spiced coconut cream with sweet bell peppers and fresh coriander.",
            "image": "samaki_nazi.jpg",
            "available": 1
        },
        # Burgers
        {
            "name": "PAWA Special Beef Burger",
            "category": "Burgers",
            "price": 7000.0,
            "description": "100% prime beef patty, melted cheese, crisp lettuce, ripe tomatoes, caramelized onions, and house secret sauce on a brioche bun.",
            "image": "burger.png",
            "available": 1
        },
        {
            "name": "PAWA Crispy Chicken Burger",
            "category": "Burgers",
            "price": 8000.0,
            "description": "Crunchy spiced chicken breast fillet, fresh crunchy coleslaw, pickles, and sweet chili mayo on toasted sesame bun.",
            "image": "burger_chicken.jpg",
            "available": 1
        },
        # Drinks
        {
            "name": "Soda Baridi (500ml PET)",
            "category": "Drinks",
            "price": 1500.0,
            "description": "Ice-cold Coca-Cola, Fanta Orange, Sprite, or Stoney Tangawizi.",
            "image": "soda.jpeg",
            "available": 1
        },
        {
            "name": "Fresh Passion & Mango Juice (500ml)",
            "category": "Drinks",
            "price": 2500.0,
            "description": "Freshly squeezed natural Tanzanian passion fruit and sweet mango nectar. Chilled, refreshing, and 100% real fruit.",
            "image": "juice.png",
            "available": 1
        },
        {
            "name": "Maji ya Kunywa (Bottled Water 1.5L)",
            "category": "Drinks",
            "price": 1000.0,
            "description": "Chilled premium Tanzanian mineral drinking water.",
            "image": "water.jpg",
            "available": 1
        },
        # Other meals
        {
            "name": "Kachumbari Salad Bowl (Extra Side)",
            "category": "Other meals",
            "price": 1500.0,
            "description": "Traditional fresh Swahili salad of thinly sliced red onions, ripe tomatoes, cucumber, pili-pili hoho, and fresh lime juice.",
            "image": "kachumbari.jpg",
            "available": 1
        }
    ]

    for item in foods_data:
        cursor.execute("SELECT id FROM foods WHERE name = ?", (item["name"],))
        row = cursor.fetchone()
        if not row:
            cursor.execute("""
                INSERT INTO foods (name, description, price, category, image, available)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (item["name"], item["description"], item["price"], item["category"], item["image"], item["available"]))
            print(f"Added food item: {item['name']} ({item['category']}) - TSh {item['price']:,.0f}")
        else:
            cursor.execute("""
                UPDATE foods SET image = ?, description = ?, price = ?, category = ?
                WHERE id = ?
            """, (item["image"], item["description"], item["price"], item["category"], row["id"]))
            print(f"Updated food item: {item['name']} -> image: {item['image']}")

    conn.commit()
    conn.close()
    print("Database seeding completed successfully.")

if __name__ == "__main__":
    seed_database()
