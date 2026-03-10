"""Worker pool for concurrent task execution."""

from __future__ import annotations

import asyncio
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from multiprocessing import cpu_count
from typing import Any, Callable, TypeVar

T = TypeVar("T")


class WorkerPool:
    """Worker pool for concurrent execution.

    Provides both ThreadPoolExecutor for I/O-bound tasks
    and ProcessPoolExecutor for CPU-bound tasks.
    """

    def __init__(
        self,
        max_workers: int | None = None,
        io_workers: int | None = None,
        cpu_workers: int | None = None,
    ) -> None:
        """Initialize worker pool.

        Args:
            max_workers: Maximum total workers (default: cpu_count * 4).
            io_workers: Number of I/O workers (default: max_workers).
            cpu_workers: Number of CPU workers (default: cpu_count).
        """
        self._max_workers = max_workers or min(32, cpu_count() * 4)
        self._io_workers = io_workers or self._max_workers
        self._cpu_workers = cpu_workers or cpu_count()

        self._io_pool: ThreadPoolExecutor | None = None
        self._cpu_pool: ProcessPoolExecutor | None = None
        self._initialized = False

    def initialize(self) -> None:
        """Initialize executor pools."""
        if not self._initialized:
            self._io_pool = ThreadPoolExecutor(max_workers=self._io_workers)
            self._cpu_pool = ProcessPoolExecutor(max_workers=self._cpu_workers)
            self._initialized = True

    def shutdown(self, wait: bool = True) -> None:
        """Shutdown executor pools.

        Args:
            wait: Whether to wait for pending tasks.
        """
        if self._io_pool:
            self._io_pool.shutdown(wait=wait)
            self._io_pool = None
        if self._cpu_pool:
            self._cpu_pool.shutdown(wait=wait)
            self._cpu_pool = None
        self._initialized = False

    def submit_io(
        self,
        fn: Callable[..., T],
        *args: Any,
        **kwargs: Any,
    ) -> asyncio.Future[T]:
        """Submit I/O-bound task to thread pool.

        Args:
            fn: Function to execute.
            *args: Positional arguments for function.
            **kwargs: Keyword arguments for function.

        Returns:
            Future representing the task result.

        Raises:
            RuntimeError: If pool not initialized.
        """
        if not self._io_pool:
            raise RuntimeError("WorkerPool not initialized. Call initialize() first.")

        loop = asyncio.get_event_loop()
        return loop.run_in_executor(
            self._io_pool,
            lambda: fn(*args, **kwargs),
        )

    def submit_cpu(
        self,
        fn: Callable[..., T],
        *args: Any,
        **kwargs: Any,
    ) -> asyncio.Future[T]:
        """Submit CPU-bound task to process pool.

        Args:
            fn: Function to execute.
            *args: Positional arguments for function.
            **kwargs: Keyword arguments for function.

        Returns:
            Future representing the task result.

        Raises:
            RuntimeError: If pool not initialized.
        """
        if not self._cpu_pool:
            raise RuntimeError("WorkerPool not initialized. Call initialize() first.")

        loop = asyncio.get_event_loop()
        return loop.run_in_executor(
            self._cpu_pool,
            lambda: fn(*args, **kwargs),
        )

    async def map_io(
        self,
        fn: Callable[..., T],
        items: list[Any],
        max_concurrent: int = 10,
    ) -> list[T]:
        """Map function over items using I/O pool.

        Args:
            fn: Function to execute.
            items: List of items to process.
            max_concurrent: Maximum concurrent tasks.

        Returns:
            List of results.
        """
        semaphore = asyncio.Semaphore(max_concurrent)

        async def process(item: Any) -> T:
            async with semaphore:
                return await self.submit_io(fn, item)

        tasks = [process(item) for item in items]
        return await asyncio.gather(*tasks)

    async def map_cpu(
        self,
        fn: Callable[..., T],
        items: list[Any],
        max_concurrent: int = 4,
    ) -> list[T]:
        """Map function over items using CPU pool.

        Args:
            fn: Function to execute.
            items: List of items to process.
            max_concurrent: Maximum concurrent tasks.

        Returns:
            List of results.
        """
        semaphore = asyncio.Semaphore(max_concurrent)

        async def process(item: Any) -> T:
            async with semaphore:
                return await self.submit_cpu(fn, item)

        tasks = [process(item) for item in items]
        return await asyncio.gather(*tasks)

    def submit_batch(
        self,
        fn: Callable[..., T],
        batch_items: list[tuple[list[Any], dict[str, Any]]],
        use_cpu: bool = False,
    ) -> list[asyncio.Future[T]]:
        """Submit a batch of tasks.

        Args:
            fn: Function to execute.
            batch_items: List of (args, kwargs) tuples for each call.
            use_cpu: Use CPU pool instead of I/O pool.

        Returns:
            List of Futures for each task.
        """
        futures: list[asyncio.Future[T]] = []
        for args, kwargs in batch_items:
            if use_cpu:
                future = self.submit_cpu(fn, *args, **kwargs)
            else:
                future = self.submit_io(fn, *args, **kwargs)
            futures.append(future)
        return futures

    async def gather_results(
        self,
        futures: list[asyncio.Future[T]],
        return_exceptions: bool = False,
    ) -> list[T | BaseException]:
        """Gather results from multiple futures.

        Args:
            futures: List of futures to gather.
            return_exceptions: If True, return exceptions instead of raising.

        Returns:
            List of results or exceptions.
        """
        if return_exceptions:
            return await asyncio.gather(*futures, return_exceptions=True)
        else:
            return await asyncio.gather(*futures)

    def __enter__(self) -> WorkerPool:
        """Enter context manager."""
        self.initialize()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit context manager."""
        self.shutdown(wait=True)


# Global default worker pool
_default_pool: WorkerPool | None = None


def get_default_pool() -> WorkerPool:
    """Get or create default worker pool.

    Returns:
        Default worker pool instance.
    """
    global _default_pool
    if _default_pool is None:
        _default_pool = WorkerPool()
        _default_pool.initialize()
    return _default_pool


def shutdown_default_pool() -> None:
    """Shutdown default worker pool."""
    global _default_pool
    if _default_pool:
        _default_pool.shutdown(wait=True)
        _default_pool = None
