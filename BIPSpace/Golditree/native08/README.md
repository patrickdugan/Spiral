# Native public qualification

Fixed public known-answer and ordinary verification timing experiment. [GOLD-08](../REPORT08.md) documents the source API review; [GOLD-09](../REPORT09.md) archives the successful native CI and measured timings. Source provenance is in pins.json. Cargo.lock is the exact checksum-verified resolved dependency graph recovered from the successful run.

From this directory on a provisioned host:

```sh
python3 fixtures.py > public-fixtures.txt
echo '609b1026a5ad835c7fc62ad0d3ef4b72e1ce5ff1d0df7386c1454d8c50765afe  public-fixtures.txt' | sha256sum --check
echo '23da6f01522fa99d2713e56e86587991ca0c4cf858c930deb6cdbc1c6e2e7445  Cargo.lock' | sha256sum --check
cargo +1.88.0 build --release --locked
./target/release/golditree-native08
```

Timings vary by host. Public fixture inputs, lockfile and source should remain fixed. The executable has no user input, secret key, signing, wallet, transaction or network interface. The library comparison does not qualify a production consensus charge.
