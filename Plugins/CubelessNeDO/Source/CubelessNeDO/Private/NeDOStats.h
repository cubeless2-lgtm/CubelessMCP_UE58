#pragma once

#include "Stats/Stats.h"

DECLARE_STATS_GROUP(TEXT("NeDO Cloth"), STATGROUP_NeDO, STATCAT_Advanced);
DECLARE_CYCLE_STAT_EXTERN(TEXT("CPU layer contacts"), STAT_NeDOLayerContacts, STATGROUP_NeDO, );
