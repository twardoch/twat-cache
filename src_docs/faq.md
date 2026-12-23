<!-- this_file: src_docs/faq.md -->
# FAQ

**Why did a method raise "cannot build a cache key"?**
Disk keys pickle all arguments, `self` included. Pass `key=`, for example
`key=lambda self, name: name`.

**Why is a failed call repeated?**
Exceptions are never cached.

**Does `ttl` work on disk?**
Yes. Expired entries are ignored and later culled by diskcache.

**Can I limit a disk cache by entry count?**
No. diskcache limits it by size (1 GB by default).

**Is it safe to point at a shared directory?**
No. Entries are unpickled when read, so anyone who can write the directory can
run code as you.
