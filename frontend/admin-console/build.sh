#!/bin/bash
#
# Project Clover Admin Console - Build Script
# This script builds the production bundle for the Admin Console
#
# Usage: bash build.sh
#

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

APP_DIR="/home/clover_admin/clover_app/frontend/admin-console"
BUILD_DIR="${APP_DIR}/dist"

echo -e "${GREEN}======================================${NC}"
echo -e "${GREEN}Project Clover Admin Console - Build${NC}"
echo -e "${GREEN}======================================${NC}"
echo ""

# Check if we're in the right directory
if [ ! -f "${APP_DIR}/package.json" ]; then
    echo -e "${RED}ERROR: package.json not found${NC}"
    echo "Please run this script from the admin-console directory"
    exit 1
fi

# Step 1: Check Node.js and npm
echo -e "${YELLOW}[1/5] Checking prerequisites...${NC}"

if ! command -v node &> /dev/null; then
    echo -e "${RED}ERROR: Node.js is not installed${NC}"
    exit 1
fi

if ! command -v npm &> /dev/null; then
    echo -e "${RED}ERROR: npm is not installed${NC}"
    exit 1
fi

NODE_VERSION=$(node -v)
NPM_VERSION=$(npm -v)

echo "  Node.js version: ${NODE_VERSION}"
echo "  npm version: ${NPM_VERSION}"
echo -e "${GREEN}  Prerequisites check passed${NC}"

# Step 2: Check environment file
echo -e "${YELLOW}[2/5] Checking environment configuration...${NC}"

if [ ! -f "${APP_DIR}/.env" ]; then
    echo -e "${YELLOW}  WARNING: .env file not found${NC}"
    echo "  Using .env.example as template"
    cp ${APP_DIR}/.env.example ${APP_DIR}/.env
    echo -e "${RED}  IMPORTANT: Update ${APP_DIR}/.env with production API URLs${NC}"
else
    echo -e "${GREEN}  .env file exists${NC}"
fi

# Display current environment
echo "  Current API configuration:"
if [ -f "${APP_DIR}/.env" ]; then
    grep "VITE_" ${APP_DIR}/.env | while read line; do
        echo "    $line"
    done
fi

# Step 3: Clean previous build
echo -e "${YELLOW}[3/5] Cleaning previous build...${NC}"

if [ -d "${BUILD_DIR}" ]; then
    rm -rf ${BUILD_DIR}
    echo -e "${GREEN}  Previous build cleaned${NC}"
else
    echo "  No previous build found"
fi

# Step 4: Install dependencies
echo -e "${YELLOW}[4/5] Installing dependencies...${NC}"

cd ${APP_DIR}
npm install

echo -e "${GREEN}  Dependencies installed${NC}"

# Step 5: Build production bundle
echo -e "${YELLOW}[5/5] Building production bundle...${NC}"

cd ${APP_DIR}
npm run build

if [ ! -d "${BUILD_DIR}" ]; then
    echo -e "${RED}  ERROR: Build failed - dist directory not created${NC}"
    exit 1
fi

# Display build statistics
echo ""
echo -e "${GREEN}Build completed successfully!${NC}"
echo ""
echo "Build statistics:"
echo "  Build directory: ${BUILD_DIR}"

if command -v du &> /dev/null; then
    BUILD_SIZE=$(du -sh ${BUILD_DIR} | cut -f1)
    echo "  Build size: ${BUILD_SIZE}"
fi

if [ -d "${BUILD_DIR}" ]; then
    FILE_COUNT=$(find ${BUILD_DIR} -type f | wc -l)
    echo "  Total files: ${FILE_COUNT}"
fi

echo ""
echo -e "${GREEN}======================================${NC}"
echo -e "${GREEN}Build completed!${NC}"
echo -e "${GREEN}======================================${NC}"
echo ""
echo "Next steps:"
echo "  1. Review .env file for correct API URLs"
echo "  2. Deploy with: sudo bash deploy.sh"
echo "  3. Or manually copy dist/ to your web server"
echo ""
echo "The built files are located at:"
echo "  ${BUILD_DIR}"
echo ""
