import { Module } from '@nestjs/common';
import { ComplianceModule } from './compliance/compliance.module';
import { SmartRouterModule } from './smart-router/smart-router.module';
import { HealthController } from './health/health.controller';

@Module({
  imports: [ComplianceModule, SmartRouterModule],
  controllers: [HealthController],
  providers: [],
})
export class AppModule {}
