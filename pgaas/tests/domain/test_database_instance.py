"""
Domain model tests for DatabaseInstance aggregate root.

These tests verify that the DatabaseInstance aggregate enforces its invariants
and business rules correctly. Tests are written BEFORE implementation (TDD Red phase).
"""

import pytest
from uuid import uuid4
from datetime import datetime, timezone

# Import will fail initially - this is expected in TDD Red phase
from src.domain.model.database_instance import DatabaseInstance
from src.domain.model.value_objects import (
    DatabaseName,
    DatabaseState,
    DatabaseCredentials,
    ConnectionInfo,
    HealthStatus,
)
from src.domain.events.database_events import (
    DatabaseInstanceProvisioningStarted,
    DatabaseInstanceProvisioned,
    DatabaseInstanceProvisioningFailed,
)


class TestDatabaseInstanceCreation:
    """Tests for creating new DatabaseInstance aggregates."""

    def test_create_database_instance_with_valid_name(self):
        """
        Test creating a DatabaseInstance with a valid name.

        Invariant: DatabaseInstance must be created with a valid DatabaseName.
        """
        name = DatabaseName("my-test-db")
        instance = DatabaseInstance(name=name)

        assert instance.name == name
        assert instance.state == DatabaseState.PROVISIONING
        assert instance.id is not None
        assert isinstance(instance.created_at, datetime)

    def test_create_database_instance_starts_in_provisioning_state(self):
        """
        Test that new DatabaseInstance starts in PROVISIONING state.

        Invariant: All new database instances begin in PROVISIONING state.
        """
        name = DatabaseName("new-db")
        instance = DatabaseInstance(name=name)

        assert instance.state == DatabaseState.PROVISIONING

    def test_create_database_instance_generates_unique_id(self):
        """
        Test that each DatabaseInstance gets a unique UUID.

        Invariant: Each database instance must have a unique identifier.
        """
        name1 = DatabaseName("db1")
        name2 = DatabaseName("db2")
        instance1 = DatabaseInstance(name=name1)
        instance2 = DatabaseInstance(name=name2)

        assert instance1.id != instance2.id

    def test_create_database_instance_publishes_provisioning_started_event(self):
        """
        Test that creating a DatabaseInstance publishes ProvisioningStarted event.

        Invariant: Domain events must be published for significant state changes.
        """
        name = DatabaseName("event-test-db")
        instance = DatabaseInstance(name=name)

        # Get domain events (implementation will provide this method)
        events = instance.get_domain_events()

        assert len(events) > 0
        assert isinstance(events[0], DatabaseInstanceProvisioningStarted)
        assert events[0].database_name == name.value


class TestDatabaseInstanceStateTransitions:
    """Tests for DatabaseInstance state transitions."""

    def test_transition_to_running_state_with_connection_info(self):
        """
        Test transitioning from PROVISIONING to RUNNING with connection info.

        Invariant: State transition to RUNNING requires valid ConnectionInfo.
        """
        name = DatabaseName("running-db")
        instance = DatabaseInstance(name=name)

        credentials = DatabaseCredentials(
            username="user_abc123",
            password="SecurePass123!SecurePass123!SecurePass123!"
        )
        connection_info = ConnectionInfo(
            host="postgres-running-db.postgres.default.svc.cluster.local",
            port=5432,
            database="postgres"
        )

        instance.mark_as_running(connection_info=connection_info, credentials=credentials)

        assert instance.state == DatabaseState.RUNNING
        assert instance.connection_info == connection_info

    def test_transition_to_running_publishes_provisioned_event(self):
        """
        Test that transitioning to RUNNING publishes Provisioned event.

        Invariant: Domain events must be published for significant state changes.
        """
        name = DatabaseName("event-running-db")
        instance = DatabaseInstance(name=name)

        credentials = DatabaseCredentials(
            username="user_xyz789",
            password="AnotherPass456!AnotherPass456!AnotherPass456!"
        )
        connection_info = ConnectionInfo(
            host="postgres-event-running-db.postgres.default.svc.cluster.local",
            port=5432,
            database="postgres"
        )

        instance.mark_as_running(connection_info=connection_info, credentials=credentials)

        events = instance.get_domain_events()
        provisioned_events = [e for e in events if isinstance(e, DatabaseInstanceProvisioned)]

        assert len(provisioned_events) > 0

    def test_transition_to_error_state_with_message(self):
        """
        Test transitioning to ERROR state with error message.

        Invariant: State transition to ERROR requires an error message.
        """
        name = DatabaseName("error-db")
        instance = DatabaseInstance(name=name)

        error_message = "Provisioning timeout: StatefulSet did not become ready within 60 seconds"
        instance.mark_as_failed(error_message=error_message)

        assert instance.state == DatabaseState.ERROR
        assert instance.error_message == error_message

    def test_transition_to_error_publishes_failed_event(self):
        """
        Test that transitioning to ERROR publishes ProvisioningFailed event.

        Invariant: Domain events must be published for significant state changes.
        """
        name = DatabaseName("event-error-db")
        instance = DatabaseInstance(name=name)

        instance.mark_as_failed(error_message="Kubernetes API error")

        events = instance.get_domain_events()
        failed_events = [e for e in events if isinstance(e, DatabaseInstanceProvisioningFailed)]

        assert len(failed_events) > 0

    def test_cannot_transition_from_running_to_provisioning(self):
        """
        Test that invalid state transitions are prevented.

        Invariant: State transitions must follow valid paths (no backwards transitions).
        """
        name = DatabaseName("invalid-transition-db")
        instance = DatabaseInstance(name=name)

        # First, transition to RUNNING
        credentials = DatabaseCredentials(username="user_test", password="Pass123!Pass123!Pass123!Pass123!Pass123!")
        connection_info = ConnectionInfo(
            host="postgres-invalid-transition-db.postgres.default.svc.cluster.local",
            port=5432,
            database="postgres"
        )
        instance.mark_as_running(connection_info=connection_info, credentials=credentials)

        # Attempting to go back to PROVISIONING should raise an error
        with pytest.raises(ValueError, match="Invalid state transition"):
            instance._transition_to_provisioning()  # This method shouldn't exist or should fail


class TestDatabaseInstanceCredentials:
    """Tests for credential management."""

    def test_credentials_set_during_provisioning(self):
        """
        Test that credentials are set when transitioning to RUNNING.

        Invariant: Credentials must be generated exactly once during provisioning.
        """
        name = DatabaseName("cred-db")
        instance = DatabaseInstance(name=name)

        credentials = DatabaseCredentials(
            username="user_cred123",
            password="SecurePassword789!SecurePassword789!SecurePassword789!"
        )
        connection_info = ConnectionInfo(
            host="postgres-cred-db.postgres.default.svc.cluster.local",
            port=5432,
            database="postgres"
        )

        instance.mark_as_running(connection_info=connection_info, credentials=credentials)

        assert instance.credentials == credentials

    def test_credentials_immutable_after_provisioning(self):
        """
        Test that credentials cannot be changed after being set.

        Invariant: Credentials are immutable once generated.
        """
        name = DatabaseName("immutable-cred-db")
        instance = DatabaseInstance(name=name)

        credentials1 = DatabaseCredentials(
            username="user_first",
            password="FirstPass123!FirstPass123!FirstPass123!FirstPass123!"
        )
        connection_info = ConnectionInfo(
            host="postgres-immutable-cred-db.postgres.default.svc.cluster.local",
            port=5432,
            database="postgres"
        )

        instance.mark_as_running(connection_info=connection_info, credentials=credentials1)

        # Attempting to set credentials again should raise an error
        credentials2 = DatabaseCredentials(
            username="user_second",
            password="SecondPass456!SecondPass456!SecondPass456!SecondPass456!"
        )

        with pytest.raises(ValueError, match="Credentials already set"):
            instance.mark_as_running(connection_info=connection_info, credentials=credentials2)


class TestDatabaseInstanceHealthStatus:
    """Tests for health status management."""

    def test_update_health_status_for_running_instance(self):
        """
        Test updating health status for a RUNNING instance.

        Invariant: Health status can only be updated for RUNNING instances.
        """
        name = DatabaseName("health-db")
        instance = DatabaseInstance(name=name)

        # First, transition to RUNNING
        credentials = DatabaseCredentials(username="user_health", password="HealthPass123!HealthPass123!HealthPass123!HealthPass123!")
        connection_info = ConnectionInfo(
            host="postgres-health-db.postgres.default.svc.cluster.local",
            port=5432,
            database="postgres"
        )
        instance.mark_as_running(connection_info=connection_info, credentials=credentials)

        # Now update health status
        health = HealthStatus(is_healthy=True)
        instance.update_health_status(health)

        assert instance.health_status == health
        assert health.is_healthy is True

    def test_cannot_update_health_status_for_provisioning_instance(self):
        """
        Test that health status cannot be updated for PROVISIONING instances.

        Invariant: Health status only applies to RUNNING instances.
        """
        name = DatabaseName("health-provisioning-db")
        instance = DatabaseInstance(name=name)

        # Instance is in PROVISIONING state
        assert instance.state == DatabaseState.PROVISIONING

        # Attempting to update health should raise an error
        health = HealthStatus(is_healthy=True)

        with pytest.raises(ValueError, match="can only update health status for RUNNING instances"):
            instance.update_health_status(health)


class TestDatabaseInstanceEquality:
    """Tests for entity equality (identity-based)."""

    def test_database_instances_equal_if_same_id(self):
        """
        Test that DatabaseInstances are equal if they have the same ID.

        Invariant: Entity equality is based on identity (ID), not attributes.
        """
        instance_id = uuid4()
        name1 = DatabaseName("db1")
        name2 = DatabaseName("db2")

        instance1 = DatabaseInstance(name=name1, id=instance_id)
        instance2 = DatabaseInstance(name=name2, id=instance_id)

        assert instance1 == instance2

    def test_database_instances_not_equal_if_different_id(self):
        """
        Test that DatabaseInstances are not equal if they have different IDs.

        Invariant: Entity equality is based on identity (ID), not attributes.
        """
        name = DatabaseName("same-name")

        instance1 = DatabaseInstance(name=name)
        instance2 = DatabaseInstance(name=name)

        assert instance1 != instance2
