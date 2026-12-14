from __future__ import annotations

from collections.abc import Sequence

import pytest

from xdist.remote import Producer
from xdist.workermanage import WorkerController

from .loadscope import LoadScopeScheduling


class LoadGroupScheduling(LoadScopeScheduling):
    """Implement load scheduling across nodes, but grouping test by xdist_group mark.

    This class behaves very much like LoadScopeScheduling, but it groups tests by xdist_group mark
    instead of the module or class to which they belong to.
    """

    def __init__(self, config: pytest.Config, log: Producer | None = None) -> None:
        super().__init__(config, log)
        if log is None:
            self.log = Producer("loadgroupsched")
        else:
            self.log = log.loadgroupsched
        self._group_by_nodeid: dict[str, str] = {}

    def add_node_collection(
        self,
        node: WorkerController,
        collection: Sequence[str],
        group_names: Sequence[str | None] | None = None,
    ) -> None:
        if group_names is not None:
            assert len(collection) == len(group_names)
            self._group_by_nodeid.update(
                (nodeid, group_name)
                for nodeid, group_name in zip(collection, group_names, strict=False)
                if group_name is not None
            )
        super().add_node_collection(node, collection)

    def _split_scope(self, nodeid: str) -> str:
        """Determine the scope (grouping) of a nodeid.

        There are usually 3 cases for a nodeid::

            example/loadsuite/test/test_beta.py::test_beta0
            example/loadsuite/test/test_delta.py::Delta1::test_delta0
            example/loadsuite/epsilon/__init__.py::epsilon.epsilon

        #. Function in a test module.
        #. Method of a class in a test module.
        #. Doctest in a function in a package.

        With loadgroup, a test marked with ``xdist_group`` is grouped by that
        name instead. The names are recorded per nodeid by
        ``add_node_collection``, so they can contain any character::

            example/loadsuite/test/test_gamma.py::test_beta0  # xdist_group("gname")
            example/loadsuite/test/test_delta.py::Gamma1::test_gamma0  # xdist_group("gname")

        Tests are grouped in a single work unit when they have the same group
        name. In the above example, scopes will be::

            example/loadsuite/test/test_beta.py::test_beta0
            example/loadsuite/test/test_delta.py::Delta1::test_delta0
            example/loadsuite/epsilon/__init__.py::epsilon.epsilon
            gname
            gname
        """
        return self._group_by_nodeid.get(nodeid, nodeid)
