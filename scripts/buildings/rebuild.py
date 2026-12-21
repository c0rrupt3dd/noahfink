"""Build all school models: python scripts/buildings/rebuild.py"""
import jkg
import ksoe
import rossall

if __name__ == '__main__':
    for school in (jkg, ksoe, rossall):
        school.build()
