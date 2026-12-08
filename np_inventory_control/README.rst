Inventory Adjustment Control
=============================

Require an independent manager review before applying a physical inventory count whose absolute difference meets a company-configured threshold. The approval request records the requested count, the on-hand snapshot, the variance, the business reason, and the reviewer. On approval, Odoo's normal inventory adjustment workflow creates the stock move.

Features
========

* Company-specific approval enablement and quantity threshold.
* Approval requests linked to a product, stock quant, location, and lot/serial number.
* Requester, reviewer, reason, variance, state, and timestamps retained for audit.
* Requester cannot approve their own request.
* Large adjustments applied through the standard Odoo inventory adjustment workflow after approval.
* Direct application of a large count is blocked through ``stock.quant.action_apply_inventory``.
* Stock changes after submission are detected; stale requests must be recounted.

Configuration
=============

#. Install the addon and assign the ``Inventory Control User`` group to users who count stock and submit adjustment requests.
#. Assign ``Inventory Control Manager`` to users who review requests. Managers also need the standard Inventory Administrator access implied by this group.
#. A Settings Administrator opens the company form and enables ``Require Approval for Large Inventory Adjustments``. Configure the absolute difference threshold in the product's default unit of measure.
#. Counted stock differences smaller than the threshold can be applied through the regular Inventory Physical Inventory screen. Differences at or above the threshold must be recorded as an Adjustment Request.
#. Create a request from Inventory → Inventory Control → Adjustment Requests. Select the existing inventory line, enter the physical count and a reason, then submit it for review.
#. A different Inventory Control Manager reviews the request and selects ``Approve and Apply`` or enters a review note and rejects it.

The threshold applies to the absolute quantity difference for a single quant, including its product, location, lot/serial, package, and owner dimensions. Requests require a company-specific stock location. Shared locations without a company are not eligible because approval settings are company-specific.

Behavior and limits
===================

The addon covers Odoo's stock quant inventory application path. It does not change incoming receipts, deliveries, transfers, scrap, or other stock moves. The threshold is a quantity threshold, not a monetary valuation threshold. Odoo's standard stock move and inventory history remain the source of truth for the applied adjustment.

Development notes
=================

The module uses OCA-style addon naming and separation of models, views, access controls, and data; ORM-based business logic; explicit groups and record rules; translatable messages; and stable Odoo model extension points. It is independently authored and is not an OCA-maintained addon.
