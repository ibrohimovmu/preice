CREATE TABLE users_smm (
                    user_id INTEGER PRIMARY KEY,
                    full_name TEXT,
                    balance REAL DEFAULT 0,
                    invited_by INTEGER,
                    referral_count INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )

CREATE TABLE orders_smm (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    service_id INTEGER,
                    quantity INTEGER,
                    price REAL,
                    remote_order_id TEXT,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )

CREATE TABLE sqlite_sequence(name,seq)

CREATE TABLE white_label_bots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner_id INTEGER,
                    token TEXT UNIQUE,
                    username TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )

