<?xml version="1.0" encoding="ISO-8859-1"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <!-- docgen-profiler :: billing_statement variant 05 (template id T021) -->
  <xsl:output method="xml" indent="yes" encoding="UTF-8"/>

  <xsl:template match="/customer">
    <document type="billing_statement" templateId="T021">
      <recipient>
        <xsl:value-of select="name"/>
      </recipient>
      <policyNumber>
        <xsl:value-of select="policy"/>
      </policyNumber>

      <!-- conditional disclosure: only certain states require this clause -->
      <xsl:choose>
        <xsl:when test="state = 'CA' or state = 'NY' or state = 'WA'">
          <disclosure>State-specific regulatory disclosure applies for <xsl:value-of select="state"/>.</disclosure>
        </xsl:when>
        <xsl:otherwise>
          <disclosure>Standard disclosure applies.</disclosure>
        </xsl:otherwise>
      </xsl:choose>

      <!-- eligibility / conditional business rule -->
      <xsl:choose>
        <xsl:when test="status = 'active'">
          <eligibility>eligible</eligibility>
        </xsl:when>
        <xsl:otherwise>
          <eligibility>not-eligible</eligibility>
        </xsl:otherwise>
      </xsl:choose>

      <!-- numeric formatting: two decimal places, matches currency rendering rules -->
      <premium>
        <xsl:value-of select="format-number(premium, '0.00')"/>
      </premium>
    </document>
  </xsl:template>
</xsl:stylesheet>
