"""List every knowledge card and whether it is ready for users.  Run: python -m siris.card_report"""
from siris.engine.cards import report

if __name__ == "__main__":
    print(report())
