# Run on Snowflake

You need a Snowflake account where you can use the `ACCOUNTADMIN` role. A trial account works. The warehouse is the smallest size and pauses after 60 seconds without work.

## 1. Create the objects

Paste `setup.sql` into a Snowflake SQL file and choose **Run all**. The normal run button runs only one statement.

## 2. Create a sign-in key

Run this outside the project folder, so the key can never be committed:

```bash
mkdir -p ~/.snowflake-keys && cd ~/.snowflake-keys
openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out claims_key.p8 -nocrypt
openssl rsa -in claims_key.p8 -pubout -out claims_key.pub
chmod 600 claims_key.p8
```

Copy the text between the `BEGIN` and `END` lines of `claims_key.pub`, then run this in the worksheet:

```sql
alter user "YOUR_USER" set rsa_public_key = 'PASTE_THE_PUBLIC_KEY_TEXT';
```

Keep the quotes, and match the capitals and dots shown by `select current_user();`.

## 3. Load and build

From the project folder:

```bash
pip install -e ".[dev,snowflake]"
export SNOWFLAKE_ACCOUNT=yourorg-youraccount
export SNOWFLAKE_USER=YOUR_LOGIN_NAME
export SNOWFLAKE_PRIVATE_KEY_PATH=~/.snowflake-keys/claims_key.p8
claims generate
claims snowflake
```

`YOUR_LOGIN_NAME` is what you type to sign in. On some accounts it is your email address rather than your username.

## 4. Check it

```sql
select row_outcome, count(*) from claims.intermediate.int_claims_checked group by 1;
```

The counts should match the table in the main README: 5,886 current, 247 superseded and 114 rejected.

## Remove everything

```sql
drop database claims;
drop warehouse claims_wh;
drop role claims_transformer;
```
