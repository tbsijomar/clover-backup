#!/bin/bash
# Quick pgvector installation script for Ubuntu/Debian PostgreSQL servers
# Run this on your PostgreSQL server (192.168.2.70)

echo "🚀 Installing pgvector for PostgreSQL..."

# Detect PostgreSQL version
PG_VERSION=$(psql --version | grep -oP '\d+' | head -1)
echo "📦 Detected PostgreSQL version: $PG_VERSION"

# Update package list
echo "📥 Updating package list..."
sudo apt-get update

# Install pgvector
echo "📦 Installing postgresql-$PG_VERSION-pgvector..."
sudo apt-get install -y postgresql-$PG_VERSION-pgvector

# Check if installation was successful
if [ $? -eq 0 ]; then
    echo "✅ pgvector installed successfully!"
    
    # Restart PostgreSQL
    echo "🔄 Restarting PostgreSQL..."
    sudo systemctl restart postgresql
    
    echo ""
    echo "✅ Installation complete!"
    echo ""
    echo "Next steps:"
    echo "1. Exit this server: exit"
    echo "2. Run migrations from your local machine:"
    echo "   python run_migrations.py"
else
    echo "❌ Failed to install pgvector"
    echo ""
    echo "Alternative: Install from source"
    echo "1. sudo apt-get install -y postgresql-server-dev-$PG_VERSION build-essential git"
    echo "2. cd /tmp && git clone --branch v0.5.1 https://github.com/pgvector/pgvector.git"
    echo "3. cd pgvector && make && sudo make install"
    echo "4. sudo systemctl restart postgresql"
fi
