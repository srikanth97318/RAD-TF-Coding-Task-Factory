# Repository Integrity

RAD-TF validates the target repository through read-only Git operations.

Checks include:

- target directory existence;
- valid Git work tree;
- configured base commit is exactly 40 hexadecimal characters;
- current `HEAD` equals the configured base commit;
- tracked modifications and untracked files;
- clean or dirty working tree;
- Python and selected dependency versions.

The implementation is in [rad_tf/integrity/repository.py](../rad_tf/integrity/repository.py). It does not run `git reset`, `git clean`, `git checkout`, or any other modification command.

CLI examples:

```bash
python -m rad_tf.cli inspect-repository
python -m rad_tf.cli verify-integrity
```

The verify command exits 0 only when the configured target passes every applicable integrity check. It exits 1 for a verification failure and 2 for an operational/configuration error.
