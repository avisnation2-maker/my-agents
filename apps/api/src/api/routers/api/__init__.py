"""The public API tree under ``/api``.

The Mistral Apps gateway fronts these routes and authenticates every request
before it reaches the API, so the group itself declares no additional
dependency and its routes are anonymous at the application level.
"""

from fastapi import params

dependencies: tuple[params.Depends, ...] = ()
