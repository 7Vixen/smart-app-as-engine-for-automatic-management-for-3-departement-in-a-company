import { Module } from '@nestjs/common';
import { SmartRouterService } from './smart-router.service';

@Module({
  providers: [SmartRouterService],
  exports: [SmartRouterService],
})
export class SmartRouterModule {}
