"""Explicit encrypted export queue. Downloaded archives never enter the launch database."""

import os, json, uuid, getpass, argparse
from pathlib import Path
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def cipher(password, salt):
    return AESGCM(
        Scrypt(salt=salt, length=32, n=2**16, r=8, p=1).derive(password.encode())
    )


def encrypt(body, password):
    salt = os.urandom(16)
    nonce = os.urandom(12)
    return salt + nonce + cipher(password, salt).encrypt(nonce, body, b"RewindOS-1")


def decrypt(data, password):
    return cipher(password, data[:16]).decrypt(data[16:28], data[28:], b"RewindOS-1")


def flush(client, bucket, prefix, root):
    for path in root.glob("*.rwo"):
        client.put_object(
            Bucket=bucket,
            Key=prefix + path.name,
            Body=path.read_bytes(),
            IfNoneMatch="*",
        )
        path.unlink()


def login():
    import boto3

    region = os.environ["AWS_REGION"]
    userpool = os.environ["REWIND_POOL"]
    auth = boto3.client("cognito-idp", region_name=region).initiate_auth(
        ClientId=os.environ["REWIND_CLIENT"],
        AuthFlow="USER_PASSWORD_AUTH",
        AuthParameters={
            "USERNAME": input("Cognito account > "),
            "PASSWORD": getpass.getpass(),
        },
    )
    if "AuthenticationResult" not in auth:
        raise RuntimeError("Additional sign-in challenge unsupported")
    logins = {
        f"cognito-idp.{region}.amazonaws.com/{userpool}": auth["AuthenticationResult"][
            "IdToken"
        ]
    }
    identity = boto3.client("cognito-identity", region_name=region)
    uid = identity.get_id(IdentityPoolId=os.environ["REWIND_IDENTITY"], Logins=logins)[
        "IdentityId"
    ]
    keys = identity.get_credentials_for_identity(IdentityId=uid, Logins=logins)[
        "Credentials"
    ]
    return (
        boto3.client(
            "s3",
            region_name=region,
            aws_access_key_id=keys["AccessKeyId"],
            aws_secret_access_key=keys["SecretKey"],
            aws_session_token=keys["SessionToken"],
        ),
        uid + "/",
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action", choices=["queue", "upload", "list", "download", "delete"]
    )
    parser.add_argument("name", nargs="?")
    parser.add_argument("--out")
    args = parser.parse_args()
    root = Path.home() / ".rewindos-queue"
    root.mkdir(exist_ok=True, mode=0o700)
    if args.action == "queue":
        secret = getpass.getpass("New archive passphrase > ")
        if len(secret) < 16 or secret != getpass.getpass("Repeat > "):
            raise ValueError("Use at least 16 matching characters")
        data = Path(args.name).read_bytes()
        if not isinstance(json.loads(data), list):
            raise ValueError("Expected JSON export")
        target = root / (str(uuid.uuid4()) + ".rwo")
        target.write_bytes(encrypt(data, secret))
        print(target.name)
        return
    bucket = os.environ["REWIND_BUCKET"]
    client, prefix = login()
    if args.action == "upload":
        files = list(root.glob("*.rwo"))
        print([p.name for p in files])
        if (
            input(f"Upload all listed archives to {bucket}/{prefix}? Type UPLOAD > ")
            == "UPLOAD"
        ):
            flush(client, bucket, prefix, root)
    elif args.action == "list":
        total = 0
        for page in client.get_paginator("list_objects_v2").paginate(
            Bucket=bucket, Prefix=prefix
        ):
            for x in page.get("Contents", []):
                print(x["Key"], x["Size"])
                total += x["Size"]
        print(total, "bytes")
    else:
        key = prefix + str(uuid.UUID(args.name.removesuffix(".rwo"))) + ".rwo"
        if args.action == "delete":
            if input("Type DELETE to remove " + key + " > ") == "DELETE":
                client.delete_object(Bucket=bucket, Key=key)
        else:
            data = client.get_object(Bucket=bucket, Key=key)["Body"].read()
            body = decrypt(data, getpass.getpass("Archive passphrase > "))
            with open(args.out, "xb") as f:
                f.write(body)


if __name__ == "__main__":
    main()
