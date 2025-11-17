"""Unit tests for CustomerService."""

import pytest
from crm_service.schemas import CustomerCreate, CustomerUpdate
from crm_service.services.customer_service import CustomerService
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_create_customer(test_db: AsyncSession, test_tenant_id: str) -> None:
    """
    Test customer creation.

    Args:
        test_db: Test database session
        test_tenant_id: Test tenant ID
    """
    service = CustomerService(test_db, test_tenant_id)

    request = CustomerCreate(
        name="John Doe",
        email="john@example.com",
        phone="555-1234",
        customer_type="INDIVIDUAL",
    )

    customer = await service.create_customer(request)

    assert customer is not None
    assert customer.name == "John Doe"
    assert customer.email == "john@example.com"
    assert customer.status == "NEW"


@pytest.mark.asyncio
async def test_get_customer_by_id(test_db: AsyncSession, test_tenant_id: str) -> None:
    """
    Test retrieving customer by ID.

    Args:
        test_db: Test database session
        test_tenant_id: Test tenant ID
    """
    service = CustomerService(test_db, test_tenant_id)

    # Create customer
    request = CustomerCreate(
        name="Jane Doe",
        email="jane@example.com",
        customer_type="INDIVIDUAL",
    )
    customer = await service.create_customer(request)
    customer_id = customer.id

    # Retrieve customer
    retrieved = await service.get_customer_by_id(customer_id)

    assert retrieved is not None
    assert retrieved.id == customer_id
    assert retrieved.name == "Jane Doe"


@pytest.mark.asyncio
async def test_update_customer(test_db: AsyncSession, test_tenant_id: str) -> None:
    """
    Test updating customer.

    Args:
        test_db: Test database session
        test_tenant_id: Test tenant ID
    """
    service = CustomerService(test_db, test_tenant_id)

    # Create customer
    request = CustomerCreate(
        name="Bob Smith",
        email="bob@example.com",
        customer_type="INDIVIDUAL",
    )
    customer = await service.create_customer(request)
    customer_id = customer.id

    # Update customer
    update = CustomerUpdate(
        name="Robert Smith",
        status="QUALIFIED",
    )
    updated = await service.update_customer(customer_id, update)

    assert updated is not None
    assert updated.name == "Robert Smith"
    assert updated.status == "QUALIFIED"


@pytest.mark.asyncio
async def test_delete_customer(test_db: AsyncSession, test_tenant_id: str) -> None:
    """
    Test deleting (soft delete) customer.

    Args:
        test_db: Test database session
        test_tenant_id: Test tenant ID
    """
    service = CustomerService(test_db, test_tenant_id)

    # Create customer
    request = CustomerCreate(
        name="Alice Brown",
        email="alice@example.com",
        customer_type="INDIVIDUAL",
    )
    customer = await service.create_customer(request)
    customer_id = customer.id

    # Delete customer
    result = await service.delete_customer(customer_id)

    assert result is True

    # Verify soft delete (deleted_at is set)
    deleted = await service.get_customer_by_id(customer_id)
    assert deleted is None  # Should not be found due to soft delete filter


@pytest.mark.asyncio
async def test_list_customers(test_db: AsyncSession, test_tenant_id: str) -> None:
    """
    Test listing customers with pagination.

    Args:
        test_db: Test database session
        test_tenant_id: Test tenant ID
    """
    service = CustomerService(test_db, test_tenant_id)

    # Create multiple customers
    for i in range(5):
        request = CustomerCreate(
            name=f"Customer {i}",
            email=f"customer{i}@example.com",
            segment="SME",
            customer_type="INDIVIDUAL",
        )
        await service.create_customer(request)

    # List customers
    customers, total = await service.list_customers(page=1, page_size=10)

    assert len(customers) == 5
    assert total == 5


@pytest.mark.asyncio
async def test_list_customers_with_filtering(
    test_db: AsyncSession, test_tenant_id: str
) -> None:
    """
    Test listing customers with segment filtering.

    Args:
        test_db: Test database session
        test_tenant_id: Test tenant ID
    """
    service = CustomerService(test_db, test_tenant_id)

    # Create customers with different segments
    for i in range(3):
        request = CustomerCreate(
            name=f"SME Customer {i}",
            email=f"sme{i}@example.com",
            segment="SME",
            customer_type="INDIVIDUAL",
        )
        await service.create_customer(request)

    for i in range(2):
        request = CustomerCreate(
            name=f"Enterprise Customer {i}",
            email=f"enterprise{i}@example.com",
            segment="ENTERPRISE",
            customer_type="INDIVIDUAL",
        )
        await service.create_customer(request)

    # List SME customers
    sme_customers, sme_total = await service.list_customers(segment="SME")

    assert sme_total == 3
    assert len(sme_customers) == 3
