    print(f"WEAK COMPONENTS: {comps} | independent cycles (E-V+C): {len(phys) - len(verts) + comps}")
    zero = sum(1 for e in edges if float(e["weight_min"]) == 0)
    print(f"ZERO-WEIGHT ARCS: {zero}")
    modes_used = set()
    for p in transport:
        modes_used |= phys[p] - {"walk"}
    print(f"MINIMA: vertices>=30: {len(verts) >= 30}")
    print(f"MINIMA: connections>=50 (total): {len(phys) >= 50}")
    print(f"MINIMA: connections>=50 (transport only): {len(transport) >= 50}")
    print(f"MINIMA: transport modes>=2: {len(modes_used) >= 2}")
    print(f"Exclusions encountered in box: {len(seen_excl)} of {len(EXCLUDE)}")


if __name__ == "__main__":
    main()