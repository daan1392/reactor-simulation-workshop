# Workshop nuclear data

A small OpenMC library cut from the official [ENDF/B-VIII.0 HDF5 library](https://openmc.org/data).
The cross sections are unchanged; only nuclides and temperatures that the workshop does not need are left out.

| | Full library | Workshop library |
| --- | --- | --- |
| Download | 3.4 GB | 0.9 GB |
| On disk | 13.7 GB | 2.7 GB |
| Files | 690 (including photon data) | 297 |
| Neutron temperatures | 250, 294, 600, 900, 1200, 2500 K | 294, 600, 900, 1200 K |

Photon data are not included, so photon transport does not work with this library.
A material at another temperature gives an error, unless you let OpenMC interpolate:
`settings.temperature = {'method': 'interpolation'}`.

## Rebuild it

Edit `nuclides.txt` to add a nuclide, then:

```bash
wget -O full.tar.xz https://anl.box.com/shared/static/uhbxlrx7hvxqw27psymfbhi7bx7s6u6a.xz
mkdir full && tar -xf full.tar.xz -C full
python nuclear-data/build_library.py full/endfb-viii.0-hdf5 library
tar -cJf workshop-endfb-viii.0.tar.xz -C library .
sha256sum workshop-endfb-viii.0.tar.xz
split -n 2 --numeric-suffixes=1 -a 1 workshop-endfb-viii.0.tar.xz workshop-endfb-viii.0.tar.xz.part
```

Upload both parts to a GitHub release, and update the URL and checksum in the `Dockerfile`.
