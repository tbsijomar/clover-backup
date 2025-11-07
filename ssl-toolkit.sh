#!/bin/bash
# SSL Utility Script
# Description: A simple interactive CLI for managing SSL certificate files.
# Works on Ubuntu Linux. To make it globally runnable:
#   1. Save this file as ssl-toolkit.sh
#   2. chmod +x ssl-toolkit.sh
#   3. sudo mv ssl-toolkit.sh /usr/local/bin/ssl-toolkit
# Usage: ssl-toolkit

set -e

function show_menu() {
    echo ""
    echo "==== SSL Toolkit ===="
    echo "1) Create Fullchain Certificate"
    echo "2) Validate Key and Certificate Match"
    echo "3) Validate Private Key and Fullchain Match"
    echo "4) Validate Fullchain Integrity Against CA Bundle"
    echo "5) Validate Fullchain Modulus Against Private Key"
    echo "6) Exit"
    echo "===================="
    read -p "Choose an option [1-6]: " choice
}

function get_ssl_path() {
    read -p "Enter the path to the folder containing SSL files: " ssl_path
    if [ ! -d "$ssl_path" ]; then
        echo "Error: Directory not found."
        exit 1
    fi
}

function create_fullchain() {
    get_ssl_path
    echo "Available files in $ssl_path:"
    ls "$ssl_path"

    read -p "Enter Security Certificate filename (e.g., cert.crt): " cert_file
    read -p "Enter CA Bundle filename (e.g., ca-bundle.crt): " ca_bundle_file

    cert_path="$ssl_path/$cert_file"
    ca_bundle_path="$ssl_path/$ca_bundle_file"

    if [ ! -f "$cert_path" ] || [ ! -f "$ca_bundle_path" ]; then
        echo "Error: One or both files not found."
        exit 1
    fi

    output_file="$ssl_path/fullchain.pem"
    cat "$cert_path" "$ca_bundle_path" > "$output_file"
    echo "Fullchain created: $output_file"
}

function validate_key_match() {
    get_ssl_path
    echo "Available files in $ssl_path:"
    ls "$ssl_path"

    read -p "Enter Security Certificate filename (e.g., cert.crt): " cert_file
    read -p "Enter Private Key filename (e.g., private.key): " key_file

    cert_path="$ssl_path/$cert_file"
    key_path="$ssl_path/$key_file"

    if [ ! -f "$cert_path" ] || [ ! -f "$key_path" ]; then
        echo "Error: Certificate or key file not found."
        exit 1
    fi

    cert_modulus=$(openssl x509 -noout -modulus -in "$cert_path" | openssl md5)
    key_modulus=$(openssl rsa -noout -modulus -in "$key_path" | openssl md5)

    echo "Comparing moduli..."
    if [ "$cert_modulus" == "$key_modulus" ]; then
        echo "✅ Certificate and key match."
    else
        echo "❌ Certificate and key do NOT match."
    fi
}

function validate_private_key_fullchain_match() {
    get_ssl_path
    echo "Available files in $ssl_path:"
    ls "$ssl_path"

    read -p "Enter Private Key filename (e.g., private.key): " key_file
    read -p "Enter Fullchain filename (e.g., fullchain.pem): " fullchain_file

    key_path="$ssl_path/$key_file"
    fullchain_path="$ssl_path/$fullchain_file"

    if [ ! -f "$key_path" ] || [ ! -f "$fullchain_path" ]; then
        echo "Error: Key or fullchain file not found."
        exit 1
    fi

    # Extract and compare moduli
    key_modulus=$(openssl rsa -noout -modulus -in "$key_path" | openssl md5)
    fullchain_modulus=$(openssl x509 -noout -modulus -in "$fullchain_path" | openssl md5)

    echo "Comparing moduli..."
    if [ "$key_modulus" == "$fullchain_modulus" ]; then
        echo "✅ Private key and fullchain match."
    else
        echo "❌ Private key and fullchain do NOT match."
    fi
}

function validate_fullchain_integrity() {
    get_ssl_path
    echo "Available files in $ssl_path:"
    ls "$ssl_path"

    read -p "Enter Fullchain filename (e.g., fullchain.pem): " fullchain_file
    read -p "Enter CA Bundle filename (e.g., ca-bundle.crt): " ca_bundle_file

    fullchain_path="$ssl_path/$fullchain_file"
    ca_bundle_path="$ssl_path/$ca_bundle_file"

    if [ ! -f "$fullchain_path" ] || [ ! -f "$ca_bundle_path" ]; then
        echo "Error: Fullchain or CA bundle file not found."
        exit 1
    fi

    openssl verify -CAfile "$ca_bundle_path" "$fullchain_path"
}

function validate_fullchain_modulus_against_private_key() {
    get_ssl_path
    echo "Available files in $ssl_path:"
    ls "$ssl_path"

    read -p "Enter Fullchain filename (e.g., fullchain.pem): " fullchain_file
    read -p "Enter Private Key filename (e.g., private.key): " key_file

    fullchain_path="$ssl_path/$fullchain_file"
    key_path="$ssl_path/$key_file"

    if [ ! -f "$fullchain_path" ] || [ ! -f "$key_path" ]; then
        echo "Error: Fullchain or key file not found."
        exit 1
    fi

    cert_modulus=$(openssl x509 -noout -modulus -in "$fullchain_path" | openssl md5)
    key_modulus=$(openssl rsa -noout -modulus -in "$key_path" | openssl md5)

    echo "Comparing moduli..."
    if [ "$cert_modulus" == "$key_modulus" ]; then
        echo "✅ Fullchain and private key match."
    else
        echo "❌ Fullchain and private key do NOT match."
    fi
}

# Main Menu Loop
while true; do
    show_menu
    case $choice in
        1) create_fullchain ;;
        2) validate_key_match ;;
        3) validate_private_key_fullchain_match ;;
        4) validate_fullchain_integrity ;;
        5) validate_fullchain_modulus_against_private_key ;;
        6) echo "Exiting..."; exit 0 ;;
        *) echo "Invalid option. Try again." ;;
    esac
done
