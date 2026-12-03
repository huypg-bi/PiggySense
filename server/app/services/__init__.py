"""Business logic.

Public functions own their transaction (`with db.begin():`). Functions that say
"caller holds the transaction" are building blocks and never commit on their own.
"""
