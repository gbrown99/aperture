#!/bin/sh
# Creates app/.env.dev or app/.env.prod from its example and fills in the secrets with
# random values. If the file is already there, nothing changes.
#
# usage: setup-env.sh dev|prod
set -eu

name=$1
folder=$(dirname "$0")/..
file="$folder/.env.$name"

if [ -f "$file" ]; then
    echo "app/.env.$name already exists, so it was left alone."
    exit 0
fi

random_hex() {
    od -An -N"$1" -tx1 /dev/urandom | tr -d ' \n'
}

# Garage only accepts key ids that start with GK, followed by 24 hex characters.
umask 077
sed \
    -e "s/^POSTGRES_PASSWORD=\$/&$(random_hex 16)/" \
    -e "s/^JWT_ACCESS_SECRET=\$/&$(random_hex 32)/" \
    -e "s/^JWT_REFRESH_SECRET=\$/&$(random_hex 32)/" \
    -e "s/^CANVAS_TOKEN_ENCRYPTION_SECRET=\$/&$(random_hex 32)/" \
    -e "s/^OMR_ADMIN_KEY=\$/&$(random_hex 16)/" \
    -e "s/^GARAGE_RPC_SECRET=\$/&$(random_hex 32)/" \
    -e "s/^GARAGE_ACCESS_KEY_ID=\$/&GK$(random_hex 12)/" \
    -e "s/^GARAGE_SECRET_ACCESS_KEY=\$/&$(random_hex 32)/" \
    "$folder/.env.$name.example" > "$file"

echo "Created app/.env.$name with new secrets."
