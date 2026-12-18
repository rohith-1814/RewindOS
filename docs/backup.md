# Optional encrypted exports

This separate source-only utility accepts a plaintext export from Privacy. It does not sync automatically, merge accounts or import executable paths into the live database. Treat exports as sensitive. The desktop never needs AWS.

Install boto3 and cryptography into the Python environment. Configure your own private S3 bucket, Cognito user pool with a public client supporting USER_PASSWORD_AUTH, and a linked identity pool with an authenticated role restricted to that identity's prefix. Use the five AWS and REWIND account variables shown in .env.example in the current shell. Never store credentials in that file. Additional sign-in challenges are unsupported. Do not weaken an existing account policy for this tool. No real cloud operations were validated.

```powershell
python -m engine.backup queue .\workspaces.json
python -m engine.backup upload
python -m engine.backup list
python -m engine.backup download UUID.rwo --out recovered.json
python -m engine.backup delete UUID.rwo
```

Queue prompts twice for an archive passphrase of at least 16 characters. Save it securely. Each archive uses a fresh salt, scrypt and AES-GCM. Loss of the passphrase prevents recovery. The queue is the .rewindos-queue directory under the user home. Upload shows filenames, bucket and identity prefix before confirmation. Verify the intended account because the offline queue is shared across destinations for this Windows user. Failed uploads stay queued. UUID object names and conditional writes prevent accidental overwrite. If a previous response was lost, verify the remote archive by downloading before manually removing the local duplicate. Download decrypts to a new JSON file only. S3 versioning may retain older versions after deletion. Account credentials are prompted per invocation and temporary AWS credentials are kept in memory. Cloud usage may incur charges.
