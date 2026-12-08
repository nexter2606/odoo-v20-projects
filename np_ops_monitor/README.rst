Odoo Operations Monitor
=======================

This Odoo 20 Community addon provides an internal alert board for two persisted
failure signals: scheduled actions with a non-zero consecutive failure count,
and outgoing messages in the ``exception`` state. A five-minute scheduled
collector creates or refreshes one alert per failing scheduled action and one
aggregate alert for failed outgoing messages. Alerts can be acknowledged and
resolved. System administrators can open the underlying Odoo record from an
alert.

Configuration
-------------

#. Install the addon.
#. Grant the ``Operations Monitor Manager`` group to the users who should review
   alerts.
#. Confirm the addon scheduled action is enabled under Settings > Technical >
   Scheduled Actions.

Scope and operational notes
---------------------------

The board monitors Odoo database-level indicators. It does not collect host,
container, Nginx, PostgreSQL server, worker memory, or infrastructure metrics;
use an external monitoring stack for those signals. Odoo may deactivate a
scheduled action after repeated failures and reset its failure counter, so this
collector reports the failure counter while Odoo retains it and may not capture
every historical failure. Outgoing email errors remain subject to Odoo's mail
queue lifecycle and cleanup policy.

The module uses Odoo's normal ORM and scheduled-action framework. No direct SQL
is used.

License
-------

AGPL-3
